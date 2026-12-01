"""Revisits: solved coding / Core CS questions come back after 3, 7, 21, then 60 days."""

from datetime import timedelta

from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from apps.catalog.models import CodingDetail
from apps.core.testing import auth_client, make_catalog, make_user
from apps.progress.models import Revisit, Submission
from apps.progress.services import local_today

CASES = [{"args": {}, "expected": 1}]


def body(result="accepted", passed=1):
    return {"language": "python", "code": "x", "result": result, "passed": passed, "total": 1}


class RevisitTests(APITestCase):
    def setUp(self):
        self.data = make_catalog()
        CodingDetail.objects.filter(question__slug="two-sum").update(judge={"cases": CASES})
        self.user = make_user()
        self.client = auth_client(self.user)
        self.today = local_today(self.user)

    def submit(self, **kw):
        return self.client.post(reverse("question-submissions", args=["two-sum"]), body(**kw), format="json")

    def revisit(self):
        return Revisit.objects.get(user=self.user, question__slug="two-sum")

    def make_due(self, slug="two-sum"):
        Revisit.objects.filter(user=self.user, question__slug=slug).update(due_on=self.today)

    def test_first_solve_schedules_a_revisit_in_three_days(self):
        response = self.submit().json()
        self.assertEqual(self.revisit().due_on, self.today + timedelta(days=3))
        self.assertFalse(response["revisited"])  # a first solve isn't a revisit

    def test_a_struggle_comes_back_tomorrow(self):
        self.submit(result="wrong_answer", passed=0)
        self.submit(result="runtime_error", passed=0)
        self.submit()
        self.assertEqual(self.revisit().due_on, self.today + timedelta(days=1))

    def test_solving_again_while_due_moves_to_the_next_gap(self):
        self.submit()
        self.make_due()
        response = self.submit()
        self.assertTrue(response.json()["revisited"])
        self.assertEqual(response.json()["revisit"]["due_on"], (self.today + timedelta(days=7)).isoformat())
        self.assertEqual(self.revisit().stage, 1)
        self.submit()  # not due any more: nothing changes
        self.assertEqual(self.revisit().stage, 1)

    def test_the_gaps_grow_then_stay_at_sixty_days(self):
        self.submit()
        for expected in (7, 21, 60, 60):
            self.make_due()
            self.submit()
            self.assertEqual(self.revisit().due_on, self.today + timedelta(days=expected))

    def test_concept_questions_remembered_or_another_look(self):
        self.client.put(reverse("question-progress", args=["anagram"]), {"status": "completed"}, format="json")
        url = reverse("question-revisit", args=["anagram"])
        self.assertEqual(self.client.post(url, {"remembered": True}, format="json").status_code, 400)  # not due yet
        self.make_due("anagram")
        data = self.client.post(url, {"remembered": False}, format="json").json()["revisit"]
        self.assertEqual(data["due_on"], (self.today + timedelta(days=1)).isoformat())
        self.assertEqual(data["stage"], 0)
        self.make_due("anagram")
        data = self.client.post(url, {"remembered": True}, format="json").json()["revisit"]
        self.assertEqual(data["due_on"], (self.today + timedelta(days=7)).isoformat())

    def test_mcqs_are_not_scheduled(self):
        pct = self.data["questions"]["pct"]
        self.client.post(reverse("question-answer", args=["pct-q"]), {"option_id": self.data["options"]["B"].id}, format="json")
        self.assertFalse(Revisit.objects.filter(question=pct).exists())

    def test_due_list_and_question_page(self):
        self.submit()
        self.assertEqual(self.client.get(reverse("progress-revisits")).json()["due_count"], 0)
        self.make_due()
        data = self.client.get(reverse("progress-revisits")).json()
        self.assertEqual(data["due_count"], 1)
        self.assertEqual(data["due"][0]["question"]["slug"], "two-sum")
        self.assertTrue(data["due"][0]["due"])
        page = self.client.get(reverse("question-detail", args=["two-sum"])).json()
        self.assertTrue(page["revisit"]["due"])
        self.assertIsNone(self.client.get(reverse("question-detail", args=["max-subarray"])).json()["revisit"])

    def test_resetting_progress_clears_the_schedule_and_others_see_nothing(self):
        self.submit()
        other = auth_client(make_user(email="o@example.com"))
        self.make_due()
        self.assertEqual(other.get(reverse("progress-revisits")).json()["due_count"], 0)
        self.client.delete(reverse("question-progress", args=["two-sum"]))
        self.assertFalse(Revisit.objects.filter(user=self.user).exists())

    def test_requires_login(self):
        self.assertEqual(APIClient().get(reverse("progress-revisits")).status_code, 401)
