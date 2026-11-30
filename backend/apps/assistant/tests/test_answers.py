"""Practice answers on concept questions: AI feedback and voice transcription (stub providers, no network)."""

from types import SimpleNamespace
from unittest import mock

import groq
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework.throttling import ScopedRateThrottle

from apps.assistant import answers
from apps.assistant.llm import LLMError, LLMResult
from apps.assistant.llm.groq_provider import GroqProvider
from apps.core.testing import auth_client, make_catalog, make_user
from apps.progress.models import QuestionProgress

REVIEW = {
    "verdict": "partial",
    "score": 9,  # outside the partial band on purpose: it must be clamped to 7
    "summary": "Right idea, but you skipped the edge case.",
    "strengths": ["You counted letters.", "  ", "Linear time."],
    "missing": ["Unicode / case handling."],
    "mistakes": [],
    "tip": "Mention the complexity up front.",
}
ANSWER = "Count each letter in both strings and compare the counts."


class StubProvider:
    name = "stub"
    model = "stub-model"
    configured = True
    supports_transcription = True

    def __init__(self, data=None, error=None, text="I would count the letters."):
        self.data, self.error, self.text = data, error, text
        self.calls, self.transcribed = [], []

    def complete_json(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.data, LLMResult(stop_reason="end_turn", model=self.model)

    def transcribe(self, **kwargs):
        self.transcribed.append(kwargs)
        if self.error:
            raise self.error
        return self.text


def check_url(slug):
    return reverse("question-check-answer", args=[slug])


def audio_file(content=b"\x1aE\xdf\xa3webm-bytes", content_type="audio/webm;codecs=opus"):
    return SimpleUploadedFile("blob", content, content_type=content_type)


class AnswerCheckApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.data = make_catalog()
        self.user = make_user()
        self.client = auth_client(self.user)

    def post(self, slug="anagram", answer=ANSWER, provider=None):
        provider = provider or StubProvider(REVIEW)
        with mock.patch("apps.assistant.answers.get_provider", return_value=provider):
            return self.client.post(check_url(slug), {"answer": answer}, format="json"), provider

    def test_requires_login(self):
        self.assertEqual(APIClient().post(check_url("anagram"), {"answer": ANSWER}, format="json").status_code, 401)

    def test_returns_clean_feedback_and_sends_model_answer_and_student_answer(self):
        response, provider = self.post()
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["verdict"], "partial")
        self.assertEqual(body["score"], 7)  # clamped into the verdict's band
        self.assertEqual(body["strengths"], ["You counted letters.", "Linear time."])
        self.assertEqual(body["model"], "stub-model")
        prompt = provider.calls[0]["prompt"]
        self.assertIn("Count letters.", prompt)  # the question's model answer
        self.assertIn(f"<student_answer>\n{ANSWER}\n</student_answer>", prompt)
        self.assertEqual(provider.calls[0]["name"], "answer_review")

    def test_does_not_store_anything_or_touch_progress(self):
        self.post()
        self.assertFalse(QuestionProgress.objects.filter(user=self.user).exists())

    def test_only_concept_questions(self):
        for slug in ("pct-q", "two-sum"):
            response, provider = self.post(slug=slug)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(provider.calls, [])

    def test_unknown_or_unpublished_question_is_404(self):
        self.assertEqual(self.post(slug="nope")[0].status_code, 404)
        self.assertEqual(self.post(slug="draft-q")[0].status_code, 404)

    def test_too_short_or_too_long_answers_are_rejected_without_an_ai_call(self):
        for answer in ("idk", "x" * 4001):
            response, provider = self.post(answer=answer)
            self.assertEqual(response.status_code, 400)
            self.assertIn("answer", response.json()["error"]["fields"])
            self.assertEqual(provider.calls, [])

    def test_provider_failure_is_a_clear_error(self):
        response, _ = self.post(provider=StubProvider(error=LLMError("ASK KAFKA is busy.", retryable=True)))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["message"], "ASK KAFKA is busy.")

    def test_incomplete_review_is_retryable_error(self):
        response, _ = self.post(provider=StubProvider({**REVIEW, "summary": ""}))
        self.assertEqual(response.status_code, 503)

    def test_throttled(self):
        cache.clear()
        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"answer_check": "1/hour"}):
            self.assertEqual(self.post()[0].status_code, 200)
            self.assertEqual(self.post()[0].status_code, 429)


class TranscribeApiTests(APITestCase):
    URL = "/api/v1/assistant/transcribe/"

    def setUp(self):
        cache.clear()
        self.data = make_catalog()
        self.client = auth_client(make_user())

    def post(self, provider=None, **fields):
        provider = provider or StubProvider()
        payload = {"audio": audio_file(), **fields}
        with mock.patch("apps.assistant.answers.get_provider", return_value=provider):
            return self.client.post(self.URL, payload, format="multipart"), provider

    def test_requires_login(self):
        self.assertEqual(APIClient().post(self.URL, {"audio": audio_file()}, format="multipart").status_code, 401)

    def test_returns_text_and_primes_whisper_with_the_question(self):
        response, provider = self.post(question="anagram")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"text": "I would count the letters."})
        call = provider.transcribed[0]
        self.assertEqual(call["filename"], "answer.webm")
        self.assertIn("Anagram", call["prompt"])

    def test_safari_mp4_recordings_are_accepted(self):
        response, provider = self.post(audio=audio_file(content_type="audio/mp4"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(provider.transcribed[0]["filename"], "answer.mp4")

    def test_rejects_non_audio_empty_and_oversized_files(self):
        for upload in (audio_file(content_type="text/plain"), audio_file(content=b"")):
            response, provider = self.post(audio=upload)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(provider.transcribed, [])
        with override_settings(TRANSCRIBE_MAX_BYTES=4):
            self.assertEqual(self.post()[0].status_code, 400)

    def test_provider_without_speech_to_text(self):
        provider = StubProvider()
        provider.supports_transcription = False
        response, _ = self.post(provider=provider)
        self.assertEqual(response.status_code, 502)

    def test_status_reports_voice(self):
        self.assertTrue(self.client.get(reverse("assistant-status")).json()["voice"])  # fake provider in tests


class ReviewValidationTests(SimpleTestCase):
    def test_missing_verdict_is_retryable(self):
        with self.assertRaises(LLMError) as ctx:
            answers.validate_review({**REVIEW, "verdict": "great"})
        self.assertTrue(ctx.exception.retryable)

    def test_lists_are_capped_and_score_defaults_to_the_band(self):
        review = answers.validate_review({**REVIEW, "verdict": "correct", "score": "n/a", "missing": ["a"] * 9})
        self.assertEqual(review["score"], 9)
        self.assertEqual(len(review["missing"]), answers.LIST_LIMIT)


class GroqTranscribeTests(SimpleTestCase):
    def test_calls_whisper_in_english_with_the_hint(self):
        calls = []

        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(text="  ACID means atomicity.  ")

        client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=create)))
        provider = GroqProvider(model="openai/gpt-oss-120b", effort="low", client=client)
        text = provider.transcribe(audio=b"abc", filename="answer.webm", prompt="About DBMS")
        self.assertEqual(text, "ACID means atomicity.")
        self.assertEqual(calls[0]["model"], "whisper-large-v3")
        self.assertEqual(calls[0]["language"], "en")
        self.assertEqual(calls[0]["file"], ("answer.webm", b"abc"))
        self.assertEqual(calls[0]["prompt"], "About DBMS")

    def test_failures_become_llm_errors(self):
        def create(**kwargs):
            raise groq.APIConnectionError(request=mock.Mock())

        client = SimpleNamespace(audio=SimpleNamespace(transcriptions=SimpleNamespace(create=create)))
        with self.assertRaises(LLMError):
            GroqProvider(model="m", effort="low", client=client).transcribe(audio=b"a", filename="a.webm")


class SqlAnswerCheckTests(APITestCase):
    def test_sql_questions_send_the_reference_query_to_the_reviewer(self):
        from apps.catalog.models import Solution

        make_catalog()
        q = __import__("apps.catalog.models", fromlist=["Question"]).Question.objects.get(slug="anagram")
        q.answer_format = "sql"
        q.save()
        Solution.objects.create(question=q, language="sql", code="SELECT 1;")
        self.assertIn("Reference query", answers.review_prompt(q, "SELECT 1;"))
        q.answer_format = "text"
        self.assertNotIn("Reference query", answers.review_prompt(q, "words"))
