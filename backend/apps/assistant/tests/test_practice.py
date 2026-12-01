"""Practise with AI: generated and AI-written questions, grading, reviews (stub providers, no network)."""

import json
import random
from unittest import mock

from django.urls import reverse
from rest_framework.test import APITestCase

from apps.assistant import practice
from apps.assistant.llm import LLMError, LLMResult
from apps.assistant.models import PracticeQuestion
from apps.catalog.models import Category, Pattern, Topic
from apps.core.testing import auth_client, make_catalog, make_user

GENERATE = reverse("practice-generate")


def detail(pk, action=""):
    return reverse(f"practice-{action or 'detail'}", args=[pk])


class StubProvider:
    name = "stub"
    model = "stub-model"
    configured = True

    def __init__(self, *replies, error=None):
        self.replies, self.error, self.calls = list(replies), error, []

    def complete_json(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.replies.pop(0), LLMResult(stop_reason="end_turn", model=self.model)


MCQ = {
    "title": "Index for ranges",
    "statement": "Which index serves `BETWEEN` queries best?",
    "options": ["Hash index", "B+ tree index", "Bitmap of keys", "No index"],
    "explanation": "A B+ tree keeps keys sorted; a hash index only finds exact matches.",
    "answer": "B",
}
CONCEPT = {"title": "Deadlock", "statement": "What is a deadlock?", "model_answer": "Processes wait on each other forever."}
CODING = {
    "title": "Count pairs",
    "function_name": "count_pairs",
    "params": ["nums", "target"],
    "statement": "Count pairs below target.",
    "examples": [
        {"args_json": '{"nums": [1, 2, 3], "target": 4}', "output_json": "1", "explanation": "Only (1, 2)."},
        {"args_json": '{"nums": [1], "target": 4}', "output_json": "0", "explanation": "No pairs."},
    ],
    "tests": ['{"nums": [], "target": 1}', '{"nums": [1, 2, 3], "target": 4}', '{"wrong": 1}', "not json"],
    "constraints": ["n ≤ 50"],
    "hints": ["Sort first.", "Two pointers."],
    "approach": "Two pointers from both ends.",
    "time_complexity": "O(n)",
    "space_complexity": "O(1)",
    "solution_python": "def count_pairs(nums, target):\n    return 0",
}
REVIEW = {
    "verdict": "partial", "score": 5, "summary": "Close.", "strengths": ["Named it."], "missing": ["Conditions."],
    "mistakes": [], "tip": "Name the four conditions.",
}


class PracticeApiTests(APITestCase):
    def setUp(self):
        make_catalog()
        core = Category.objects.create(slug="core-cs", name="Core CS", glyph="◎", order=3)
        Topic.objects.create(category=core, slug="dbms", name="DBMS", order=1)
        Topic.objects.create(category=core, slug="operating-systems", name="Operating Systems", order=2)
        Pattern.objects.create(slug="two-pointers", name="Two Pointers", description="Two indexes.")
        self.user = make_user("asha@example.com")
        self.client = auth_client(self.user)

    def generate(self, provider=None, **body):
        with mock.patch("apps.assistant.practice.get_provider", return_value=provider or StubProvider()):
            return self.client.post(GENERATE, body, format="json")

    # --- aptitude: the generators, no AI ------------------------------------------------------
    def test_aptitude_topic_with_a_generator_needs_no_ai_and_hides_the_answer(self):
        provider = StubProvider()
        res = self.generate(provider, category="aptitude", topic="percentages", difficulty="medium")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["source"], "generator")
        self.assertEqual(len(res.data["options"]), 4)
        self.assertIsNone(res.data["result"])
        self.assertNotIn("answer", json.dumps(res.data["options"]))
        self.assertEqual(provider.calls, [])

        pq = PracticeQuestion.objects.get(pk=res.data["id"])
        wrong = next(label for label in "ABCD" if label != pq.answer)
        graded = self.client.post(detail(pq.pk, "answer"), {"option": wrong}, format="json")
        self.assertEqual(graded.status_code, 200)
        self.assertFalse(graded.data["is_correct"])
        self.assertEqual(graded.data["answer"], pq.answer)
        # The first answer counts: answering again doesn't change it.
        again = self.client.post(detail(pq.pk, "answer"), {"option": pq.answer}, format="json")
        self.assertFalse(again.data["is_correct"])
        self.assertEqual(self.client.get(detail(pq.pk)).data["result"]["selected"], wrong)

    def test_generated_questions_avoid_the_bank_and_recent_ones(self):
        rng = random.Random(1)
        first = practice.from_generator("percentages", "easy", avoid=[], rng=random.Random(1))
        again = practice.from_generator("percentages", "easy", avoid=[first["statement"]], rng=rng)
        self.assertNotEqual(first["statement"], again["statement"])

    # --- AI-written multiple choice -------------------------------------------------------------
    def test_ai_mcq_keeps_the_right_answer_after_shuffling(self):
        provider = StubProvider(dict(MCQ))
        res = self.generate(provider, category="core-cs", topic="dbms", kind="mcq")
        self.assertEqual(res.status_code, 201, res.data)
        pq = PracticeQuestion.objects.get(pk=res.data["id"])
        self.assertEqual(pq.source, "ai")
        self.assertEqual(pq.options["ABCD".index(pq.answer)], "B+ tree index")
        # The model was told what already exists in this topic and the difficulty.
        self.assertIn("## Topic: DBMS", provider.calls[0]["prompt"])
        self.assertIn("Difficulty", provider.calls[0]["prompt"])

    def test_a_malformed_mcq_is_a_retryable_failure_and_nothing_is_stored(self):
        bad = {**MCQ, "options": ["Same", "same", "Other", "Third"]}
        res = self.generate(StubProvider(bad), category="core-cs", topic="dbms", kind="mcq")
        self.assertEqual(res.status_code, 503)
        self.assertFalse(PracticeQuestion.objects.exists())

    def test_offline_demo_provider_explains_what_is_missing(self):
        fake = StubProvider()
        fake.name = "fake"
        res = self.generate(fake, category="core-cs", topic="dbms")
        self.assertEqual(res.status_code, 502)
        self.assertIn("GROQ_API_KEY", res.json()["error"]["message"])

    # --- explain it -----------------------------------------------------------------------------
    def test_concept_question_review_uses_its_own_model_answer(self):
        res = self.generate(StubProvider(dict(CONCEPT)), category="core-cs", topic="operating-systems", kind="concept")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["model_answer"], CONCEPT["model_answer"])
        reviewer = StubProvider(dict(REVIEW))
        with mock.patch("apps.assistant.answers.get_provider", return_value=reviewer):
            review = self.client.post(detail(res.data["id"], "review"), {"answer": "Two processes each wait for the other's lock."}, format="json")
        self.assertEqual(review.status_code, 200, review.data)
        self.assertEqual(review.data["verdict"], "partial")
        prompt = reviewer.calls[0]["prompt"]
        self.assertIn(CONCEPT["model_answer"], prompt)
        self.assertIn("<student_answer>", prompt)
        self.assertIn("Core CS · Operating Systems", prompt)

    def test_short_answers_are_rejected_before_any_ai_call(self):
        res = self.generate(StubProvider(dict(CONCEPT)), category="core-cs", topic="dbms", kind="concept")
        reviewer = StubProvider()
        with mock.patch("apps.assistant.answers.get_provider", return_value=reviewer):
            short = self.client.post(detail(res.data["id"], "review"), {"answer": "idk"}, format="json")
        self.assertEqual(short.status_code, 400)
        self.assertEqual(reviewer.calls, [])

    # --- coding ---------------------------------------------------------------------------------
    def test_coding_problem_gets_a_browser_judge_without_trusted_outputs(self):
        res = self.generate(StubProvider(dict(CODING)), category="coding", pattern="two-pointers")
        self.assertEqual(res.status_code, 201, res.data)
        judge = res.data["judge"]
        self.assertEqual(judge["entry"], "count_pairs")
        self.assertEqual([p["name"] for p in judge["params"]], ["nums", "target"])
        self.assertEqual(judge["visible"], 2)
        # Malformed and duplicate test inputs are dropped; expected outputs are computed in the browser.
        self.assertEqual([c["args"] for c in judge["cases"]], [
            {"nums": [1, 2, 3], "target": 4}, {"nums": [1], "target": 4}, {"nums": [], "target": 1},
        ])
        self.assertTrue(all(c["expected"] is None for c in judge["cases"]))
        self.assertIn("def count_pairs(nums, target):", judge["starter"]["python"])
        self.assertIn("function countPairs(nums, target)", judge["starter"]["javascript"])

    def test_coding_problem_with_a_bad_function_name_is_rejected(self):
        res = self.generate(StubProvider({**CODING, "function_name": "count pairs()"}), category="coding")
        self.assertEqual(res.status_code, 503)

    def test_code_review_reads_the_code_without_running_it(self):
        res = self.generate(StubProvider(dict(CODING)), category="coding", pattern="two-pointers")
        review = {
            "verdict": "has_bugs", "summary": "Misses pairs.", "bugs": ["nums=[1,2,3], target=4 returns 0, should be 1."],
            "time_complexity": "O(1)", "space_complexity": "O(1)", "approach": "brute_force", "better_approach": "Sort.",
            "strengths": [], "suggestions": ["Handle pairs."], "interview_tip": "Explain first.",
        }
        reviewer = StubProvider(review)
        with mock.patch("apps.assistant.practice.get_provider", return_value=reviewer):
            out = self.client.post(detail(res.data["id"], "review"), {"code": "def count_pairs(nums, target):\n    return 0", "language": "python"}, format="json")
        self.assertEqual(out.status_code, 200, out.data)
        self.assertEqual(out.data["verdict"], "has_bugs")
        self.assertEqual(len(out.data["bugs"]), 1)
        self.assertIn("<student_code>", reviewer.calls[0]["prompt"])
        self.assertEqual(self.client.get(detail(res.data["id"])).data["review"]["verdict"], "has_bugs")

    # --- scope and ownership --------------------------------------------------------------------
    def test_unknown_topic_or_pattern_outside_coding_is_a_400(self):
        self.assertEqual(self.generate(category="aptitude", topic="nope").status_code, 400)
        self.assertEqual(self.generate(category="aptitude", pattern="two-pointers").status_code, 400)
        self.assertEqual(self.generate(category="nope").status_code, 400)

    def test_another_students_question_is_a_404(self):
        res = self.generate(category="aptitude", topic="percentages")
        other = auth_client(make_user("ravi@example.com"))
        self.assertEqual(other.get(detail(res.data["id"])).status_code, 404)
        self.assertEqual(other.post(detail(res.data["id"], "answer"), {"option": "A"}, format="json").status_code, 404)

    def test_only_the_most_recent_questions_are_kept(self):
        with mock.patch.object(PracticeQuestion, "KEEP_PER_USER", 3):
            for _ in range(5):
                self.assertEqual(self.generate(category="aptitude", topic="percentages").status_code, 201)
        self.assertEqual(PracticeQuestion.objects.filter(user=self.user).count(), 3)

    def test_ai_failure_maps_to_a_friendly_error(self):
        busy = StubProvider(error=LLMError("KAFKA is busy right now.", retryable=True))
        res = self.generate(busy, category="core-cs", topic="dbms", kind="mcq")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["error"]["message"], "KAFKA is busy right now.")
