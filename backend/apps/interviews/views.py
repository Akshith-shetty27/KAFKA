from django.http import Http404, HttpResponse
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assistant.llm import LLMError
from apps.prep.models import PreparationPlan

from . import services, speech
from .models import InterviewStep, MockInterview
from .serializers import AnswerSerializer, CodeSerializer, InterviewDetailSerializer, InterviewSerializer, StartSerializer


class InterviewAIFailed(APIException):
    def __init__(self, exc: LLMError):
        super().__init__(detail=exc.user_message, code="ai_unavailable")
        self.status_code = 503 if exc.retryable else 502


def _interview(user, pk) -> MockInterview:
    interview = MockInterview.objects.filter(user=user, pk=pk).first()
    if interview is None:
        raise Http404
    return interview


def _step(user, pk, step_pk) -> InterviewStep:
    step = (InterviewStep.objects.select_related("interview", "question__coding")
            .filter(pk=step_pk, interview_id=pk, interview__user=user).first())
    if step is None:
        raise Http404
    return step


def _detail(interview, code=status.HTTP_200_OK):
    return Response(InterviewDetailSerializer(interview).data, status=code)


class InterviewListView(APIView):
    """GET /interviews/ — my past and current interviews. POST {length, plan_id?} — start one."""

    throttle_scope = "interview_start"

    def get_throttles(self):
        return super().get_throttles() if self.request.method == "POST" else []

    def get(self, request):
        rows = services.my_interviews(request.user)[:50]
        return Response(InterviewSerializer(rows, many=True).data)

    def post(self, request):
        payload = StartSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        plan = None
        if plan_id := payload.validated_data.get("plan_id"):
            plan = PreparationPlan.objects.filter(user=request.user, pk=plan_id).first()
            if plan is None:
                raise Http404
        interview = services.start_interview(request.user, length=payload.validated_data["length"], plan=plan)
        return _detail(interview, status.HTTP_201_CREATED)


class InterviewDetailView(APIView):
    """GET / DELETE /interviews/{id}/"""

    def get(self, request, pk):
        return _detail(_interview(request.user, pk))

    def delete(self, request, pk):
        _interview(request.user, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StepActionView(APIView):
    """POST /interviews/{id}/steps/{step_id}/{answer|followup|code|skip}/"""

    throttle_scope = "interview_answer"
    action = None

    def post(self, request, pk, step_pk):
        step = _step(request.user, pk, step_pk)
        if self.action == "answer":
            payload = AnswerSerializer(data=request.data)
            payload.is_valid(raise_exception=True)
            services.answer_step(step, payload.validated_data["answer"])
        elif self.action == "followup":
            payload = AnswerSerializer(data=request.data)
            payload.is_valid(raise_exception=True)
            services.answer_followup(step, payload.validated_data["answer"])
        elif self.action == "code":
            payload = CodeSerializer(data=request.data)
            payload.is_valid(raise_exception=True)
            services.submit_code(step, **payload.validated_data)
        else:
            services.skip_step(step)
        return _detail(step.interview)


class FinishView(APIView):
    """POST /interviews/{id}/finish/ — end the interview and write the report (also retries a failed report)."""

    throttle_scope = "interview_answer"

    def post(self, request, pk):
        interview = _interview(request.user, pk)
        try:
            services.finish(interview)
        except LLMError as exc:
            raise InterviewAIFailed(exc) from exc
        return _detail(interview)


class StepSpeechView(APIView):
    """
    GET /interviews/{id}/steps/{step_id}/speech/?part=prompt|followup&voice=diana — the interviewer
    reading this question aloud (audio/wav). 503 when the voice isn't available right now (the
    browser then uses the device's own voice).
    """

    throttle_scope = "interview_speech"

    def get(self, request, pk, step_pk):
        step = _step(request.user, pk, step_pk)
        part = request.query_params.get("part", "prompt")
        if part not in speech.PARTS:
            raise Http404
        voice = speech.voice_or_default(request.query_params.get("voice"))
        try:
            audio = speech.synthesize(speech.spoken_text(step, part), voice)
        except LLMError as exc:
            raise InterviewAIFailed(LLMError(exc.user_message, retryable=True)) from exc
        response = HttpResponse(audio, content_type="audio/wav")
        response["Cache-Control"] = "private, max-age=86400"
        return response
