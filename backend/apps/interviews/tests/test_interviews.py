"""Mock interviews: building the sitting, answering, follow-ups, time limit, report (stub AI, no network)."""

from datetime import timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.assistant.llm import LLMError, LLMResult
from apps.catalog.models import Category, CodingDetail, Question, Topic
from apps.core.testing import auth_client, make_user
from apps.interviews import content
from apps.interviews.models import InterviewStep, MockInterview
from apps.prep.models import PlanItem, PlanPhase, PreparationPlan
from apps.progress.models import QuestionProgress

JUDGE = {"kind": "function", "entry": "f", "params": [], "returns": None, "compare": "exact", "visible": 1,
         "cases": [{"args": {}, "expected": 1}], "starter": {"python": "def f():\n    pass\n", "javascript": ""}}


class StubProvider:
    name = "stub"
    model = "stub-model"
    configured = True

    def __init__(self, *, fail=()):
        self.fail = set(fail)
        self.calls = []

    def complete_json(self, *, name, prompt, **kwargs):
        self.calls.append(name)
        if name in self.fail:
            raise LLMError("ASK KAFKA is busy.", retryable=True)
        if name == "interview_followup":
            return {"followup": "Why does that matter for indexing?", "score": 7, "notes": "Good basics."}, LLMResult("end_turn", self.model)
        if name == "hr_questions":
            return {"questions": ["Why Acme, specifically?", "Tell me about Acme's products you've used."]}, LLMResult("end_turn", self.model)
        return {
            "score": 140, "readiness": "almost", "summary": "Solid technical basics; HR answers need examples.",
            "rounds": [{"kind": "coding", "score": 8, "comment": "Clean."}, {"kind": "bogus", "score": 3, "comment": "x"}],
            "steps": [{"order": 1, "score": 6, "feedback": "Structured."}, {"order": 99, "score": 9, "feedback": "ghost"},
                      {"order": 3, "score": 9, "feedback": "said it was skipped but model scored it"}],
            "strengths": ["Clear coding.", ""], "improvements": ["Use STAR for HR answers."],
        }, LLMResult("end_turn", self.model)


def make_bank():
    coding = Category.objects.create(slug="coding", name="Coding", order=1)
    core = Category.objects.create(slug="core-cs", name="Core CS", order=3)
    arrays = Topic.objects.create(category=coding, slug="arrays", name="Arrays")
    strings = Topic.objects.create(category=coding, slug="strings", name="Strings")
    dbms = Topic.objects.create(category=core, slug="dbms", name="DBMS")
    os_ = Topic.objects.create(category=core, slug="os", name="OS")
    oop = Topic.objects.create(category=core, slug="oop", name="OOP")
    coding_bank = [(arrays, "easy", JUDGE), (arrays, "medium", JUDGE), (strings, "easy", JUDGE), (strings, "medium", JUDGE),
                   (arrays, "hard", JUDGE), (strings, "easy", {**JUDGE, "kind": "design"})]  # never in an interview
    for i, (topic, difficulty, judge) in enumerate(coding_bank):
        q = Question.objects.create(topic=topic, slug=f"code-{i}", title=f"Code {i}", question_type="coding",
                                    difficulty=difficulty, statement="Solve it.", explanation="")
        CodingDetail.objects.create(question=q, approach="x", judge=judge, time_complexity="O(n)", space_complexity="O(1)")
    concept_bank = [(dbms, "easy"), (dbms, "medium"), (dbms, "medium"), (os_, "easy"), (os_, "medium"), (os_, "easy"),
                    (oop, "easy"), (oop, "medium"), (oop, "hard")]
    for i, (topic, difficulty) in enumerate(concept_bank):
        Question.objects.create(topic=topic, slug=f"cs-{i}", title=f"CS {i}", question_type="concept",
                                difficulty=difficulty, statement=f"Explain {i}.", explanation=f"Model answer {i}.")
    return {"arrays": arrays, "strings": strings, "dbms": dbms, "os": os_, "oop": oop}


class InterviewApiTests(APITestCase):
    def setUp(self):
        self.topics = make_bank()
        self.user = make_user()
        self.client = auth_client(self.user)
        self.provider = StubProvider()
        patcher = mock.patch("apps.interviews.services.get_provider", side_effect=lambda: self.provider)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self, **body):
        response = self.client.post(reverse("interview-list"), {"length": "short", **body}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def act(self, data, step, action, body=None):
        return self.client.post(reverse(f"interview-step-{action}", args=[data["id"], step["id"]]), body or {}, format="json")

    def test_requires_login(self):
        self.assertEqual(APIClient().post(reverse("interview-list"), {"length": "short"}, format="json").status_code, 401)

    def test_short_interview_has_the_right_rounds_and_a_30_minute_clock(self):
        data = self.start()
        self.assertEqual([s["kind"] for s in data["steps"]], ["warmup", "coding", "concept", "concept", "concept", "hr"])
        self.assertEqual(data["steps"][1]["question"]["difficulty"], "easy")
        self.assertIn("judge", data["steps"][1]["question"]["coding"])
        minutes = (MockInterview.objects.get().deadline - timezone.now()).total_seconds() / 60
        self.assertAlmostEqual(minutes, 30, delta=1)
        self.assertEqual(self.provider.calls, [])  # no AI call to start a general interview

    def test_questions_are_pitched_at_freshers(self):
        for length in ("short", "full", "short", "full"):
            data = self.start(length=length)
            levels = {s["kind"]: [] for s in data["steps"]}
            for s in data["steps"]:
                if s["question"]:
                    levels[s["kind"]].append(s["question"]["difficulty"])
            with self.subTest(length=length):
                self.assertNotIn("hard", levels["coding"] + levels["concept"])
                self.assertNotIn("code-5", [s["question"]["slug"] for s in data["steps"] if s["question"]])  # design problem
                expected = content.STRUCTURE[length]
                self.assertEqual(levels["coding"], expected["coding"])
                self.assertEqual(levels["concept"], expected["concept"])
            MockInterview.objects.all().delete()

    def test_core_cs_questions_come_from_different_subjects(self):
        topics = [s["question"]["topic"] for s in self.start()["steps"] if s["kind"] == "concept"]
        self.assertEqual(len(set(topics)), len(topics))

    def test_full_interview_has_two_coding_problems_and_more_questions(self):
        kinds = [s["kind"] for s in self.start(length="full")["steps"]]
        self.assertEqual(kinds.count("coding"), 2)
        self.assertEqual(kinds.count("concept"), 4)
        self.assertEqual(kinds.count("hr"), 2)

    def test_unfinished_questions_come_first(self):
        for q in Question.objects.filter(question_type="concept")[:3]:
            QuestionProgress.objects.create(user=self.user, question=q, status="completed", completed_at=timezone.now())
        done = set(Question.objects.filter(progress_records__user=self.user).values_list("slug", flat=True))
        concept_slugs = {s["question"]["slug"] for s in self.start()["steps"] if s["kind"] == "concept"}
        self.assertFalse(concept_slugs & done)

    def test_a_study_plan_follows_the_company(self):
        plan = PreparationPlan.objects.create(
            user=self.user, role="Backend Engineer", company="Acme", job_description="x" * 300, summary="s",
            provider="stub", model="m", research={"summary": "Acme asks DBMS.", "rounds": [{"name": "Tech", "details": "DBMS"}],
                                                 "frequently_asked": ["DBMS"]},
        )
        phase = PlanPhase.objects.create(plan=plan, order=1, kind="core_cs", title="Core CS")
        item = PlanItem.objects.create(phase=phase, order=1, title="DBMS", category="core_cs", importance="high",
                                       reason="r", est_hours=2)
        item.topics.add(self.topics["dbms"])
        data = self.start(length="full", plan_id=plan.id)
        self.assertEqual(data["company"], "Acme")
        self.assertIn("Acme", data["steps"][0]["prompt"])  # the warm-up
        concepts = [s for s in data["steps"] if s["kind"] == "concept"]
        self.assertEqual(concepts[0]["question"]["topic"], "DBMS")  # the plan's topic first, then other subjects
        self.assertEqual([s["prompt"] for s in data["steps"] if s["kind"] == "hr"],
                         ["Why Acme, specifically?", "Tell me about Acme's products you've used."])

    def test_someone_elses_plan_is_404(self):
        other = PreparationPlan.objects.create(user=make_user(email="o@example.com"), role="r", job_description="x",
                                               summary="s", provider="p", model="m")
        response = self.client.post(reverse("interview-list"), {"length": "short", "plan_id": other.id}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_concept_answer_gets_a_follow_up_and_private_notes(self):
        data = self.start()
        concept = data["steps"][2]
        data = self.act(data, concept, "answer", {"answer": "Normalization removes redundancy."}).json()
        step = data["steps"][2]
        self.assertEqual(step["stage"], "followup")
        self.assertEqual(step["followup"], "Why does that matter for indexing?")
        self.assertNotIn("notes", step)  # the interviewer's notes stay private
        self.assertNotIn("model_answer", step["question"])  # no peeking during the interview
        self.assertEqual(InterviewStep.objects.get(pk=step["id"]).notes["score"], 7)
        data = self.act(data, step, "followup", {"answer": "Fewer rows to scan."}).json()
        self.assertEqual(data["steps"][2]["stage"], "done")

    def test_a_failed_follow_up_never_stalls_the_interview(self):
        self.provider.fail = {"interview_followup"}
        data = self.start()
        step = self.act(data, data["steps"][2], "answer", {"answer": "An answer."}).json()["steps"][2]
        self.assertEqual(step["followup"], "Can you give me a concrete example of that, and say where it matters in a real system?")

    def test_warmup_and_hr_answers_are_done_in_one_go(self):
        data = self.start()
        data = self.act(data, data["steps"][0], "answer", {"answer": "I'm Asha, I built a chess engine."}).json()
        self.assertEqual(data["steps"][0]["stage"], "done")
        self.assertEqual(self.provider.calls, [])

    def test_coding_submission_then_complexity_question(self):
        data = self.start()
        coding = data["steps"][1]
        self.assertEqual(self.act(data, coding, "answer", {"answer": "words"}).status_code, 400)  # code, not words
        body = {"language": "python", "code": "def f():\n    return 1\n", "result": "accepted", "passed": 1, "total": 1}
        step = self.act(data, coding, "code", body).json()["steps"][1]
        self.assertEqual(step["followup"], content.CODING_FOLLOWUP)
        self.assertEqual(step["code_result"], {"result": "accepted", "passed": 1, "total": 1})

    def test_failed_code_gets_a_different_follow_up(self):
        data = self.start()
        body = {"language": "python", "code": "def f():\n    return 2\n", "result": "wrong_answer", "passed": 0, "total": 1}
        step = self.act(data, data["steps"][1], "code", body).json()["steps"][1]
        self.assertEqual(step["followup"], content.CODING_UNSOLVED_FOLLOWUP)

    def test_empty_and_repeated_answers_are_rejected(self):
        data = self.start()
        warmup = data["steps"][0]
        self.assertEqual(self.act(data, warmup, "answer", {"answer": "   "}).status_code, 400)
        self.act(data, warmup, "answer", {"answer": "Hi."})
        self.assertEqual(self.act(data, warmup, "answer", {"answer": "Again."}).status_code, 400)
        self.assertEqual(self.act(data, warmup, "skip").status_code, 400)

    def test_skip(self):
        data = self.start()
        data = self.act(data, data["steps"][5], "skip").json()
        self.assertEqual(data["steps"][5]["status"], "skipped")

    def test_answers_after_the_clock_are_refused(self):
        data = self.start()
        MockInterview.objects.update(deadline=timezone.now() - timedelta(minutes=5))
        response = self.act(data, data["steps"][0], "answer", {"answer": "Late."})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Time's up", response.json()["error"]["message"])

    def test_finish_writes_a_validated_report_and_reveals_model_answers(self):
        data = self.start()
        data = self.act(data, data["steps"][0], "answer", {"answer": "Hello, I'm Asha."}).json()
        response = self.client.post(reverse("interview-finish", args=[data["id"]]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        report = data["report"]
        self.assertEqual(data["status"], "completed")
        self.assertEqual(report["score"], 100)  # clamped
        self.assertEqual([r["kind"] for r in report["rounds"]], ["coding"])  # unknown kinds dropped
        orders = [s["order"] for s in report["steps"]]
        self.assertEqual(orders, list(range(1, 7)))  # every step, no ghosts
        self.assertEqual(report["steps"][2]["score"], 0)  # step 3 was skipped
        self.assertEqual(report["strengths"], ["Clear coding."])
        self.assertTrue(all(s["status"] in ("answered", "skipped") for s in data["steps"]))
        self.assertIn("model_answer", data["steps"][2]["question"])
        # Finishing again returns the stored report without another AI call.
        calls = len(self.provider.calls)
        self.client.post(reverse("interview-finish", args=[data["id"]]))
        self.assertEqual(len(self.provider.calls), calls)

    def test_a_failed_report_can_be_retried(self):
        data = self.start()
        self.act(data, data["steps"][0], "answer", {"answer": "Hello."})
        self.provider.fail = {"interview_report"}
        self.assertEqual(self.client.post(reverse("interview-finish", args=[data["id"]])).status_code, 503)
        interview = MockInterview.objects.get()
        self.assertEqual(interview.status, "completed")
        self.assertIsNone(interview.report)
        self.provider.fail = set()
        self.assertEqual(self.client.post(reverse("interview-finish", args=[data["id"]])).json()["report"]["readiness"], "almost")

    def test_all_skipped_needs_no_ai(self):
        data = self.start()
        report = self.client.post(reverse("interview-finish", args=[data["id"]])).json()["report"]
        self.assertEqual(report["score"], 0)
        self.assertEqual(self.provider.calls, [])

    def test_only_my_interviews(self):
        data = self.start()
        other = auth_client(make_user(email="other@example.com"))
        self.assertEqual(other.get(reverse("interview-detail", args=[data["id"]])).status_code, 404)
        self.assertEqual(other.post(reverse("interview-step-answer", args=[data["id"], data["steps"][0]["id"]]),
                                    {"answer": "x"}, format="json").status_code, 404)
        self.assertEqual(len(self.client.get(reverse("interview-list")).json()), 1)
        self.assertEqual(other.get(reverse("interview-list")).json(), [])


class SpeechProvider(StubProvider):
    supports_speech = True

    def __init__(self, **kw):
        super().__init__(**kw)
        self.spoken = []

    def speak(self, *, text, voice, model):
        self.spoken.append((text, voice))
        if "speak" in self.fail:
            raise LLMError("busy", retryable=True)
        return b"RIFF....WAVEfake"


class InterviewSpeechTests(APITestCase):
    def setUp(self):
        import tempfile

        from django.test import override_settings

        make_bank()
        self.client = auth_client(make_user())
        self.provider = SpeechProvider()
        for target in ("apps.interviews.services.get_provider", "apps.interviews.speech.get_provider"):
            patcher = mock.patch(target, side_effect=lambda: self.provider)
            patcher.start()
            self.addCleanup(patcher.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        override = override_settings(TTS_CACHE_DIR=__import__("pathlib").Path(tmp.name), TTS_VOICES=["diana", "hannah"])
        override.enable()
        self.addCleanup(override.disable)
        self.data = self.client.post(reverse("interview-list"), {"length": "short"}, format="json").json()

    def speech(self, step, **params):
        return self.client.get(reverse("interview-step-speech", args=[self.data["id"], step["id"]]), params)

    def test_speaks_the_question_and_caches_it(self):
        warmup = self.data["steps"][0]
        first = self.speech(warmup, voice="hannah")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first["Content-Type"], "audio/wav")
        self.assertEqual(first.content, b"RIFF....WAVEfake")
        self.assertEqual(self.provider.spoken, [(warmup["prompt"].replace("’", "’"), "hannah")])
        self.speech(warmup, voice="hannah")
        self.assertEqual(len(self.provider.spoken), 1)  # second time from the cache

    def test_coding_steps_get_a_spoken_introduction_not_the_whole_statement(self):
        self.speech(self.data["steps"][1])
        self.assertTrue(self.provider.spoken[0][0].startswith("Here's a coding problem: Code"))

    def test_follow_up_and_unknown_voice(self):
        concept = self.data["steps"][2]
        self.client.post(reverse("interview-step-answer", args=[self.data["id"], concept["id"]]), {"answer": "x"}, format="json")
        self.speech(concept, part="followup", voice="robot")
        self.assertEqual(self.provider.spoken[-1], ("Why does that matter for indexing?", "diana"))  # default voice

    def test_markdown_is_stripped_for_speech(self):
        from apps.interviews.speech import speakable

        self.assertEqual(speakable("Explain **ACID** with `SQL`:\n```sql\nSELECT 1;\n```"), "Explain ACID with SQL:")

    def test_failures_are_503_so_the_browser_falls_back(self):
        self.provider.fail = {"speak"}
        self.assertEqual(self.speech(self.data["steps"][0]).status_code, 503)

    def test_bad_part_and_other_users(self):
        self.assertEqual(self.speech(self.data["steps"][0], part="anything").status_code, 404)
        other = auth_client(make_user(email="o@example.com"))
        url = reverse("interview-step-speech", args=[self.data["id"], self.data["steps"][0]["id"]])
        self.assertEqual(other.get(url).status_code, 404)

    def test_detail_lists_voices_only_when_speech_works(self):
        self.assertEqual(self.data["voices"], ["diana", "hannah"])
        self.provider.supports_speech = False
        self.assertEqual(self.client.get(reverse("interview-detail", args=[self.data["id"]])).json()["voices"], [])


class SqlQuestionInterviewTests(APITestCase):
    def test_sql_questions_get_a_spoken_intro_and_their_format(self):
        from apps.catalog.models import Solution
        from apps.interviews.speech import spoken_text

        make_bank()
        q = Question.objects.get(slug="cs-0")
        q.answer_format = "sql"
        q.title = "Find duplicate emails"
        q.save()
        Solution.objects.create(question=q, language="sql", code="SELECT email FROM users GROUP BY email HAVING COUNT(*) > 1;")
        interview = MockInterview.objects.create(user=make_user(), length="short", deadline=timezone.now() + timedelta(minutes=30))
        step = InterviewStep.objects.create(interview=interview, order=1, kind="concept", question=q, prompt=q.statement)
        self.assertEqual(spoken_text(step, "prompt"),
                         "Here's a SQL question: Find duplicate emails. The tables and an example are on your screen. "
                         "Write the query, and tell me how it works.")
        from apps.interviews import prompts

        report = prompts.report_prompt(interview, [step])
        self.assertIn("Reference query", report)
        self.assertIn("HAVING COUNT(*) > 1", report)
