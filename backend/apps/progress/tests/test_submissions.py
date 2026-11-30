"""Code submissions (results reported by the in-browser runner) and the solved-per-day heatmap."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.catalog.models import CodingDetail
from apps.core.testing import auth_client, make_catalog, make_user
from apps.progress.models import ActivityEvent, QuestionProgress, Submission

CASES = [{"args": {"nums": [1]}, "expected": 1}] * 3


def url(slug="two-sum"):
    return reverse("question-submissions", args=[slug])


def body(**overrides):
    return {"language": "python", "code": "def two_sum(nums): ...", "result": "accepted", "passed": 3, "total": 3,
            "runtime_ms": 12.5, **overrides}


class SubmissionApiTests(APITestCase):
    def setUp(self):
        self.data = make_catalog()
        CodingDetail.objects.filter(question__slug="two-sum").update(judge={"cases": CASES})
        self.user = make_user()
        self.client = auth_client(self.user)

    def test_requires_login(self):
        self.assertEqual(APIClient().post(url(), body(), format="json").status_code, 401)

    def test_accepted_submission_completes_the_question_once(self):
        first = self.client.post(url(), body(), format="json")
        self.assertEqual(first.status_code, 201)
        self.assertTrue(first.json()["first_solve"])
        self.assertEqual(first.json()["progress"]["status"], "completed")
        again = self.client.post(url(), body(), format="json").json()
        self.assertFalse(again["first_solve"])
        self.assertEqual(ActivityEvent.objects.filter(user=self.user, event_type="completed").count(), 1)
        self.assertEqual(Submission.objects.filter(user=self.user).count(), 2)

    def test_wrong_answer_is_stored_without_completing(self):
        response = self.client.post(url(), body(result="wrong_answer", passed=1), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json()["first_solve"])
        self.assertFalse(QuestionProgress.objects.filter(user=self.user, status="completed").exists())

    def test_inconsistent_results_are_rejected(self):
        for bad in (body(passed=2), body(total=2, passed=2), body(result="wrong_answer"), body(passed=4)):
            with self.subTest(bad=bad):
                self.assertEqual(self.client.post(url(), bad, format="json").status_code, 400)
        self.assertFalse(Submission.objects.exists())

    def test_only_coding_questions(self):
        self.assertEqual(self.client.post(url("anagram"), body(), format="json").status_code, 400)
        self.assertEqual(self.client.post(url("nope"), body(), format="json").status_code, 404)

    def test_list_shows_only_my_submissions_newest_first(self):
        self.client.post(url(), body(result="wrong_answer", passed=0), format="json")
        self.client.post(url(), body(), format="json")
        auth_client(make_user(email="other@example.com")).post(url(), body(), format="json")
        rows = self.client.get(url()).json()
        self.assertEqual([r["result"] for r in rows], ["accepted", "wrong_answer"])


class HeatmapTests(APITestCase):
    def setUp(self):
        self.data = make_catalog()
        self.user = make_user()
        self.client = auth_client(self.user)
        q = self.data["questions"]

        def solve(question, days_ago, result="accepted"):
            Submission.objects.create(
                user=self.user, question=question, language="python", code="x", result=result,
                passed=1 if result == "accepted" else 0, total=1,
                created_at=timezone.now() - timedelta(days=days_ago),
            )

        solve(q["two_sum"], 0)
        solve(q["two_sum"], 0)  # same question twice today: counts once
        solve(q["max_sub"], 0)
        solve(q["max_sub"], 1)
        solve(q["two_sum"], 3, result="wrong_answer")  # not a solve

    def test_counts_distinct_questions_solved_per_day(self):
        data = self.client.get(reverse("progress-heatmap"), {"days": 7}).json()
        self.assertEqual(len(data["series"]), 7)
        self.assertEqual([d["solved"] for d in data["series"][-4:]], [0, 0, 1, 2])
        self.assertEqual(data["total_solved"], 2)
        self.assertEqual(data["active_days"], 2)
        self.assertEqual(data["current_streak"], 2)

    def test_range_is_validated(self):
        self.assertEqual(self.client.get(reverse("progress-heatmap"), {"days": 1000}).status_code, 400)
        self.assertEqual(len(self.client.get(reverse("progress-heatmap")).json()["series"]), 365)
