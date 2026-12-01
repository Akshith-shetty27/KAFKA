from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assistant import code_review
from apps.assistant.llm import LLMError
from apps.catalog.selectors import published_questions
from apps.catalog.serializers import ProgressStateSerializer

from . import selectors, services
from .models import Revisit, Submission
from .serializers import (
    ActivityQuerySerializer,
    HeatmapQuerySerializer,
    AnswerInputSerializer,
    AnswerResultSerializer,
    PlanSerializer,
    ProgressUpdateSerializer,
    RecentProgressSerializer,
    RecentQuerySerializer,
    ExplanationInputSerializer,
    RevisitInputSerializer,
    RevisitsSerializer,
    SubmissionInputSerializer,
    SubmissionSerializer,
)


def _get_question(slug):
    question = published_questions().filter(slug=slug).first()
    if question is None:
        raise Http404
    return question


class QuestionAttemptView(APIView):
    """POST /questions/{slug}/attempt/ — the user opened/started this question."""

    def post(self, request, slug):
        progress = services.record_attempt(request.user, _get_question(slug))
        return Response(ProgressStateSerializer(progress).data)


class QuestionAnswerView(APIView):
    """POST /questions/{slug}/answer/ {option_id} — grade an MCQ answer server-side."""

    def post(self, request, slug):
        question = _get_question(slug)
        payload = AnswerInputSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        result = services.submit_answer(request.user, question, payload.validated_data["option_id"])
        return Response({**AnswerResultSerializer(result).data, "plan_ticks": getattr(result.progress, "plan_ticks", [])})


class QuestionProgressView(APIView):
    """
    PUT    /questions/{slug}/progress/ {"status": "completed"} — mark done
    DELETE /questions/{slug}/progress/                       — reset my progress
    """

    def put(self, request, slug):
        question = _get_question(slug)
        payload = ProgressUpdateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        progress = services.mark_completed(request.user, question)
        return Response({**ProgressStateSerializer(progress).data, "plan_ticks": getattr(progress, "plan_ticks", [])})

    def delete(self, request, slug):
        services.reset_progress(request.user, _get_question(slug))
        return Response(status=status.HTTP_204_NO_CONTENT)


class SummaryView(APIView):
    """GET /progress/summary/ — dashboard totals, accuracy, streak, per-category progress."""

    def get(self, request):
        return Response(selectors.summary(request.user))


class ActivityView(APIView):
    """GET /progress/activity/?days=7 — per-day counts in the user's timezone."""

    def get(self, request):
        query = ActivityQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        days = query.validated_data["days"]
        return Response({"days": days, "series": selectors.daily_activity(request.user, days)})


class RecentView(APIView):
    """GET /progress/recent/?limit=10 — questions I touched most recently."""

    def get(self, request):
        query = RecentQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        records = selectors.recent_progress(request.user, query.validated_data["limit"])
        return Response(RecentProgressSerializer(records, many=True).data)


class PlanView(APIView):
    """GET /progress/plan/ — today's plan and recommended topics."""

    def get(self, request):
        return Response(PlanSerializer(selectors.todays_plan(request.user)).data)


class InsightsView(APIView):
    """GET /progress/insights/ — per-topic completion and accuracy, difficulty breakdown, focus areas."""

    def get(self, request):
        return Response(selectors.insights(request.user))


class SubmissionListView(APIView):
    """
    GET  /questions/{slug}/submissions/ — my latest 20 submissions on this question
    POST /questions/{slug}/submissions/ {language, code, result, passed, total, runtime_ms}
         → {submission, progress, first_solve}; an accepted submission completes the question.
    """

    throttle_scope = "submission"

    def get_throttles(self):
        return super().get_throttles() if self.request.method == "POST" else []

    def get(self, request, slug):
        question = _get_question(slug)
        rows = Submission.objects.filter(user=request.user, question=question)[:20]
        return Response(SubmissionSerializer(rows, many=True).data)

    def post(self, request, slug):
        question = published_questions().select_related("coding").filter(slug=slug).first()
        if question is None:
            raise Http404
        payload = SubmissionInputSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        outcome = services.record_submission(request.user, question, **payload.validated_data)
        return Response(
            {
                "submission": SubmissionSerializer(outcome.submission).data,
                "progress": ProgressStateSerializer(outcome.progress).data if outcome.progress else None,
                "first_solve": outcome.first_solve,
                "revisit": _revisit_of(request.user, question),
                "revisited": outcome.revisit is not None,  # this submission completed a due revisit
                "plan_ticks": getattr(outcome.progress, "plan_ticks", []) if outcome.first_solve else [],
            },
            status=status.HTTP_201_CREATED,
        )


class HeatmapView(APIView):
    """GET /progress/heatmap/?days=365 — coding questions solved per day (the profile heatmap)."""

    def get(self, request):
        query = HeatmapQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(selectors.solved_heatmap(request.user, query.validated_data["days"]))


def _my_accepted_submission(request, slug, pk) -> Submission:
    submission = (Submission.objects.select_related("question__coding")
                  .filter(pk=pk, user=request.user, question__slug=slug).first())
    if submission is None:
        raise Http404
    if submission.result != Submission.Result.ACCEPTED:
        raise ValidationError("Reviews are for accepted solutions — get it passing first.")
    return submission


class SubmissionReviewView(APIView):
    """
    POST /questions/{slug}/submissions/{id}/review/ — an AI review of an accepted solution
    (complexity, whether it's the expected approach, what to tidy). Generated once, then stored.
    """

    throttle_scope = "code_review"

    def get_throttles(self):
        # Returning a stored review costs nothing, so it isn't throttled.
        submission = Submission.objects.filter(pk=self.kwargs["pk"], user=self.request.user).only("review").first()
        return [] if submission is not None and submission.review else super().get_throttles()

    def post(self, request, slug, pk):
        submission = _my_accepted_submission(request, slug, pk)
        try:
            review = code_review.review_code(submission)
        except LLMError as exc:
            raise AIUnavailable(exc) from exc
        return Response({"id": submission.id, "review": review})


class SubmissionExplainView(APIView):
    """POST /questions/{slug}/submissions/{id}/explain/ {explanation} — rate the student's explanation."""

    throttle_scope = "code_review"

    def post(self, request, slug, pk):
        submission = _my_accepted_submission(request, slug, pk)
        payload = ExplanationInputSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        text = payload.validated_data["explanation"]
        if len(text) < 20:
            raise ValidationError({"explanation": ["Explain a little more — your idea, why it works, and its complexity."]})
        try:
            rating = code_review.review_explanation(submission, text[:4000])
        except LLMError as exc:
            raise AIUnavailable(exc) from exc
        return Response({"id": submission.id, "explanation_review": rating})


class AIUnavailable(APIException):
    def __init__(self, exc: LLMError):
        super().__init__(detail=exc.user_message, code="ai_unavailable")
        self.status_code = 503 if exc.retryable else 502


def _revisit_of(user, question):
    revisit = Revisit.objects.filter(user=user, question=question).first()
    return selectors.revisit_state(revisit, services.local_today(user))


class RevisitListView(APIView):
    """GET /progress/revisits/ — questions due for a revisit today, and what's coming up."""

    def get(self, request):
        return Response(RevisitsSerializer(selectors.revisits(request.user)).data)


class QuestionRevisitView(APIView):
    """POST /questions/{slug}/revisit/ {remembered} — I did this due question again from memory (or need another look)."""

    def post(self, request, slug):
        question = _get_question(slug)
        payload = RevisitInputSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        services.complete_revisit(request.user, question, remembered=payload.validated_data["remembered"])
        return Response({"revisit": _revisit_of(request.user, question)})
