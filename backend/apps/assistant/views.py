import json

from django.conf import settings
from django.db.models import OuterRef, Subquery
from django.http import Http404, StreamingHttpResponse
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.parsers import MultiPartParser
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import QuestionType
from apps.catalog.selectors import published_questions

from . import answers, context, practice, services
from .llm import LLMError, get_provider
from .models import Conversation, Message, PracticeQuestion
from .serializers import (
    AnswerCheckSerializer,
    PracticeAnswerSerializer,
    PracticeGenerateSerializer,
    PracticeReviewSerializer,
    practice_payload,
    ConversationCreateSerializer,
    ConversationDetailSerializer,
    ConversationFilterSerializer,
    ConversationSerializer,
    SendMessageSerializer,
    TranscribeSerializer,
)


def _my_conversations(user):
    """Only ever the requesting user's conversations (others → 404)."""
    return Conversation.objects.filter(user=user).select_related("question__topic__category")


def _get_conversation(user, pk) -> Conversation:
    conv = _my_conversations(user).filter(pk=pk).first()
    if conv is None:
        raise Http404
    return conv


class AssistantStatusView(APIView):
    """GET /assistant/status/ — which provider answers (the UI flags offline demo mode)."""

    def get(self, request):
        provider = get_provider()
        return Response(
            {
                "provider": provider.name,
                "model": provider.model,
                "offline": provider.name == "fake",
                "configured": provider.configured,
                "voice": bool(getattr(provider, "supports_transcription", False)) and provider.configured,
            }
        )


class ConversationListView(ListAPIView):
    """
    GET  /assistant/conversations/?question=<slug>  — my conversations, newest first
    POST /assistant/conversations/ {question_slug?, title?}  — start one (optionally about a question)
    """

    serializer_class = ConversationSerializer

    def get_queryset(self):
        filters = ConversationFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        qs = _my_conversations(self.request.user)
        if slug := filters.validated_data.get("question"):
            qs = qs.filter(question__slug=slug)
        return qs

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        # Attach each conversation's latest message in one extra query.
        ids = [c.pk for c in page]
        latest = Message.objects.filter(conversation=OuterRef("conversation")).order_by("-created_at", "-id").values("id")[:1]
        last_by_conv = {
            m.conversation_id: m
            for m in Message.objects.filter(conversation_id__in=ids, id=Subquery(latest))
        }
        for c in page:
            c._last_message = last_by_conv.get(c.pk)
        return page

    def post(self, request):
        payload = ConversationCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        question = None
        if slug := payload.validated_data.get("question_slug"):
            question = published_questions().filter(slug=slug).first()
            if question is None:
                raise Http404
        conv = services.create_conversation(request.user, question=question, title=payload.validated_data.get("title", ""))
        return Response(_detail(request.user, conv), status=status.HTTP_201_CREATED)


def _detail(user, conv: Conversation) -> dict:
    messages = list(conv.messages.all())
    return ConversationDetailSerializer(
        conv,
        context={"messages": messages, "capabilities": context.capabilities(user, conv.question).as_dict()},
    ).data


class ConversationDetailView(APIView):
    """GET / DELETE /assistant/conversations/{id}/"""

    def get(self, request, pk):
        return Response(_detail(request.user, _get_conversation(request.user, pk)))

    def delete(self, request, pk):
        _get_conversation(request.user, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventStreamRenderer(BaseRenderer):
    """Lets DRF content negotiation accept `Accept: text/event-stream`.

    Successful responses are StreamingHttpResponses (not rendered by DRF);
    this renderer only formats error bodies, as JSON.
    """

    media_type = "text/event-stream"
    format = "sse"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return json.dumps(data).encode()


def _sse(events):
    for event in events:
        yield f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"


class MessageCreateView(APIView):
    """
    POST /assistant/conversations/{id}/messages/ {content, mode, hint_level?}

    Validation errors are ordinary JSON 4xx responses. On success the response
    is a Server-Sent Events stream: `start`, many `token`, then `done` or
    `error` (see services.stream_turn).
    """

    renderer_classes = [JSONRenderer, EventStreamRenderer]
    throttle_scope = "assistant"

    def post(self, request, pk):
        conv = _get_conversation(request.user, pk)
        payload = SendMessageSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        events = services.stream_turn(request.user, conv, **payload.validated_data)

        response = StreamingHttpResponse(_sse(events), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"  # tell nginx-style proxies not to buffer
        return response


# --- practice answers (concept questions) -------------------------------------------------


class AIRequestFailed(APIException):
    """An AI call failed (busy, unreachable, misconfigured). The message is safe to show the student."""

    def __init__(self, exc: LLMError):
        super().__init__(detail=exc.user_message, code="ai_unavailable")
        self.status_code = 503 if exc.retryable else 502


# Audio formats MediaRecorder produces (Chrome/Firefox: webm/ogg, Safari: mp4) plus common uploads.
AUDIO_EXTENSIONS = {"webm": "webm", "ogg": "ogg", "mp4": "mp4", "m4a": "m4a", "x-m4a": "m4a", "mpeg": "mp3",
                    "mp3": "mp3", "wav": "wav", "x-wav": "wav", "flac": "flac"}


def _concept_question(slug):
    question = published_questions().select_related("topic__category").filter(slug=slug).first()
    if question is None:
        raise Http404
    if question.question_type != QuestionType.CONCEPT:
        raise ValidationError("Only concept questions take written or spoken answers.")
    return question


class AnswerCheckView(APIView):
    """
    POST /questions/{slug}/check-answer/ {answer} — AI feedback on a practice answer.

    Concept questions only. Returns {verdict, score, summary, strengths, missing,
    mistakes, tip, model}. Nothing is stored and progress is untouched: the
    student marks the question as understood themselves.
    """

    throttle_scope = "answer_check"

    def post(self, request, slug):
        question = _concept_question(slug)
        payload = AnswerCheckSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        answer = payload.validated_data["answer"]
        if len(answer) < settings.ANSWER_MIN_CHARS:
            raise ValidationError({"answer": ["Write a little more first — a sentence or two at least."]})
        if len(answer) > settings.ANSWER_MAX_CHARS:
            raise ValidationError({"answer": [f"Keep it under {settings.ANSWER_MAX_CHARS} characters."]})
        try:
            return Response(answers.check_answer(question, answer))
        except LLMError as exc:
            raise AIRequestFailed(exc) from exc


class TranscribeView(APIView):
    """
    POST /assistant/transcribe/ (multipart: audio, question?) — a voice answer as text.

    The text is returned to the student's answer box (not stored), so they can
    correct it before asking for feedback.
    """

    throttle_scope = "transcribe"
    parser_classes = [MultiPartParser]

    def post(self, request):
        payload = TranscribeSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        audio = payload.validated_data["audio"]
        if audio.size > settings.TRANSCRIBE_MAX_BYTES:
            raise ValidationError({"audio": ["That recording is too long. Keep answers to a few minutes."]})
        if audio.size == 0:
            raise ValidationError({"audio": ["The recording is empty. Check your microphone and try again."]})
        subtype = (audio.content_type or "").split(";")[0].removeprefix("audio/").removeprefix("video/")
        extension = AUDIO_EXTENSIONS.get(subtype)
        if extension is None:
            raise ValidationError({"audio": ["Unsupported audio format."]})
        question = None
        if slug := payload.validated_data.get("question"):
            question = published_questions().select_related("topic").filter(slug=slug).first()
        try:
            text = answers.transcribe_answer(audio.read(), filename=f"answer.{extension}", question=question)
        except LLMError as exc:
            raise AIRequestFailed(exc) from exc
        return Response({"text": text})


# --- Practise with AI -----------------------------------------------------------------------------

def _my_practice_question(user, pk) -> PracticeQuestion:
    pq = PracticeQuestion.objects.filter(user=user, pk=pk).first()
    if pq is None:
        raise Http404
    return pq


class PracticeGenerateView(APIView):
    """
    POST /practice/ {category, topic?, pattern?, difficulty?, kind?} — a new question for this student.

    Aptitude topics with a generator get a freshly generated question (no AI);
    other topics get one written by the AI. → 201 with the question (no answer key).
    """

    throttle_scope = "practice_generate"

    def post(self, request):
        payload = PracticeGenerateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            pq = practice.generate(request.user, **payload.validated_data)
        except LLMError as exc:
            raise AIRequestFailed(exc) from exc
        return Response(practice_payload(pq), status=status.HTTP_201_CREATED)


class PracticeDetailView(APIView):
    """GET /practice/{id}/ — one of my practice questions (so a refresh keeps it)."""

    def get(self, request, pk):
        return Response(practice_payload(_my_practice_question(request.user, pk)))


class PracticeAnswerView(APIView):
    """POST /practice/{id}/answer/ {option} — grade a multiple-choice answer (the first answer counts)."""

    def post(self, request, pk):
        pq = _my_practice_question(request.user, pk)
        payload = PracticeAnswerSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        return Response(practice.answer_mcq(pq, payload.validated_data["option"].upper()))


class PracticeReviewView(APIView):
    """
    POST /practice/{id}/review/ — AI feedback on an attempt.

    Concept questions: {answer} → the same feedback as bank questions.
    Coding problems: {code, language} → an AI code review (the code is read, not run).
    """

    throttle_scope = "answer_check"

    def post(self, request, pk):
        pq = _my_practice_question(request.user, pk)
        payload = PracticeReviewSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data
        try:
            if pq.question_type == "coding":
                code = data.get("code", "")
                if len(code.strip()) < 10:
                    raise ValidationError({"code": ["Write your solution first."]})
                if len(code) > 10000:
                    raise ValidationError({"code": ["That's too long for a review — keep it under 10,000 characters."]})
                return Response(practice.review_code(pq, code, data["language"]))
            answer = data.get("answer", "")
            if len(answer) < settings.ANSWER_MIN_CHARS:
                raise ValidationError({"answer": ["Write a little more first — a sentence or two at least."]})
            if len(answer) > settings.ANSWER_MAX_CHARS:
                raise ValidationError({"answer": [f"Keep it under {settings.ANSWER_MAX_CHARS} characters."]})
            return Response(practice.review_concept(pq, answer))
        except LLMError as exc:
            raise AIRequestFailed(exc) from exc
