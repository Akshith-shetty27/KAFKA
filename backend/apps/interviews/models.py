"""
Mock interviews: one timed sitting (30 or 45 minutes) with an AI interviewer.

    MockInterview — the sitting: length, deadline, optional study plan (company
                    pattern), status, and the report card written at the end.
    InterviewStep — one question in it, in order: a warm-up, coding problems
                    (solved in the editor), Core CS questions (spoken or
                    typed, each with one follow-up) and HR questions.

A step moves answer → follow-up (if any) → done. The interviewer's private
notes on an answer are kept for the report and never shown mid-interview,
the way a real interviewer doesn't grade you out loud.
"""

from django.conf import settings
from django.db import models

from apps.catalog.models import Question
from apps.core.models import TimeStampedModel
from apps.prep.models import PreparationPlan


class MockInterview(TimeStampedModel):
    class Length(models.TextChoices):
        SHORT = "short", "30 minutes"
        FULL = "full", "45 minutes"

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mock_interviews")
    length = models.CharField(max_length=8, choices=Length.choices)
    plan = models.ForeignKey(PreparationPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name="mock_interviews")
    company = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.IN_PROGRESS)
    deadline = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    # Written by the AI when the interview ends: scores, per-question feedback, strengths, improvements.
    report = models.JSONField(null=True, blank=True)
    model = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"])]

    def __str__(self):
        return f"{self.user} · {self.get_length_display()} · {self.status}"


class InterviewStep(models.Model):
    class Kind(models.TextChoices):
        WARMUP = "warmup", "Warm-up"
        CODING = "coding", "Coding"
        CONCEPT = "concept", "Core CS"
        HR = "hr", "HR"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ANSWERED = "answered", "Answered"
        SKIPPED = "skipped", "Skipped"

    interview = models.ForeignKey(MockInterview, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveSmallIntegerField()
    kind = models.CharField(max_length=8, choices=Kind.choices)
    question = models.ForeignKey(Question, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    prompt = models.TextField(help_text="What the interviewer asks (Markdown for bank questions).")
    answer = models.TextField(blank=True)
    # Coding steps: the submitted code and how the browser judge scored it.
    code = models.TextField(blank=True)
    language = models.CharField(max_length=12, blank=True)
    code_result = models.JSONField(null=True, blank=True, help_text="{result, passed, total}")
    followup = models.TextField(blank=True)
    followup_answer = models.TextField(blank=True)
    notes = models.JSONField(null=True, blank=True, help_text="The interviewer's private notes on the answer.")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["interview", "order"]
        constraints = [models.UniqueConstraint(fields=["interview", "order"], name="unique_step_order_per_interview")]

    def __str__(self):
        return f"{self.interview_id} · {self.order} · {self.kind}"

    @property
    def stage(self) -> str:
        """'answer' → 'followup' → 'done'."""
        if self.status != self.Status.PENDING:
            return "done"
        answered = bool(self.answer or self.code_result)
        if answered and self.followup and not self.followup_answer:
            return "followup"
        return "done" if answered else "answer"
