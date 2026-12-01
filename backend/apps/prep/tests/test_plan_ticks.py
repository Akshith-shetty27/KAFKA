"""Study-plan practice items tick themselves off when enough questions in their topics are solved."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.core.testing import auth_client, make_catalog, make_user
from apps.prep.models import PlanItem, PlanPhase, PreparationPlan
from apps.prep.services import practice_target
from apps.progress.models import QuestionProgress


class PlanTickTests(APITestCase):
    def setUp(self):
        self.data = make_catalog()
        self.user = make_user()
        self.client = auth_client(self.user)
        self.plan = PreparationPlan.objects.create(user=self.user, role="SDE", job_description="x" * 300, summary="s",
                                                   provider="stub", model="m")
        phase = PlanPhase.objects.create(plan=self.plan, order=1, kind="coding", title="Coding")
        self.item = PlanItem.objects.create(phase=phase, order=1, title="Arrays practice", category="dsa",
                                            importance="high", reason="r", est_hours=1)
        self.item.topics.add(self.data["questions"]["two_sum"].topic)  # Arrays: two coding questions
        mcq_phase = PlanPhase.objects.create(plan=self.plan, order=2, kind="aptitude", title="Aptitude")
        self.mcq_item = PlanItem.objects.create(phase=mcq_phase, order=1, title="Percentages", category="aptitude",
                                                importance="medium", reason="r", est_hours=1)
        self.mcq_item.topics.add(self.data["questions"]["pct"].topic)  # one MCQ

    def complete(self, slug):
        return self.client.put(reverse("question-progress", args=[slug]), {"status": "completed"}, format="json").json()

    def detail_item(self, item):
        plan = self.client.get(reverse("plan-detail", args=[self.plan.id])).json()
        return next(i for p in plan["phases"] for i in p["items"] if i["id"] == item.id)

    def test_target_is_about_two_per_hour_capped_by_what_exists(self):
        self.assertEqual(practice_target(1, 50), 3)
        self.assertEqual(practice_target(4, 50), 8)
        self.assertEqual(practice_target(12, 50), 10)
        self.assertEqual(practice_target(4, 2), 2)

    def test_ticks_off_when_the_goal_is_reached_and_says_so(self):
        first = self.complete("two-sum")
        self.assertEqual(first["plan_ticks"], [])
        self.assertEqual(self.detail_item(self.item)["practice"], {"solved": 1, "target": 2})
        second = self.complete("max-subarray")
        self.assertEqual(second["plan_ticks"], [{"plan_id": self.plan.id, "item_id": self.item.id, "title": "Arrays practice"}])
        item = self.detail_item(self.item)
        self.assertTrue(item["completed"])
        self.assertTrue(item["auto_completed"])

    def test_solves_from_before_the_plan_do_not_count(self):
        self.complete("two-sum")
        QuestionProgress.objects.filter(user=self.user).update(completed_at=self.plan.created_at - timedelta(days=1))
        self.complete("max-subarray")
        self.item.refresh_from_db()
        self.assertIsNone(self.item.completed_at)
        self.assertEqual(self.detail_item(self.item)["practice"]["solved"], 1)

    def test_a_correct_mcq_answer_counts_too(self):
        response = self.client.post(reverse("question-answer", args=["pct-q"]),
                                    {"option_id": self.data["options"]["B"].id}, format="json").json()
        self.assertEqual([t["title"] for t in response["plan_ticks"]], ["Percentages"])

    def test_unticking_by_hand_clears_the_automatic_flag(self):
        self.complete("two-sum")
        self.complete("max-subarray")
        url = reverse("plan-item", args=[self.plan.id, self.item.id])
        self.client.patch(url, {"completed": False}, format="json")
        self.item.refresh_from_db()
        self.assertIsNone(self.item.completed_at)
        self.assertFalse(self.item.auto_completed)

    def test_other_users_and_already_done_items_are_left_alone(self):
        other = make_user(email="o@example.com")
        auth_client(other).put(reverse("question-progress", args=["two-sum"]), {"status": "completed"}, format="json")
        auth_client(other).put(reverse("question-progress", args=["max-subarray"]), {"status": "completed"}, format="json")
        self.item.refresh_from_db()
        self.assertIsNone(self.item.completed_at)
        PlanItem.objects.filter(pk=self.item.pk).update(completed_at=timezone.now())
        self.complete("two-sum")
        self.assertEqual(self.complete("max-subarray")["plan_ticks"], [])
