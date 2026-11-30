"""
Three tables:

* `QuestionProgress` — the *current state* of one user on one question
  ("have I finished this?"). One row per (user, question).
* `ActivityEvent` — an append-only *history* of what happened and when.
  Daily activity, streaks and answer accuracy are computed from it, so no
  counters are stored twice.
* `Revisit` — spaced repetition: when a solved question comes back to be
  done again from memory.
* `Submission` — every "Submit" of code on a coding question, with its
  result. An accepted submission completes the question; the activity heatmap
  counts the questions solved per day from it.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.catalog.models import Question, QuestionOption


class QuestionProgress(models.Model):
    class Status(models.TextChoices):
        ATTEMPTED = "attempted", "Attempted"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="question_progress")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="progress_records")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ATTEMPTED)

    # MCQ only: how many times an answer was submitted, and how the last and
    # first submissions went.
    answer_count = models.PositiveIntegerField(default=0)
    is_correct = models.BooleanField(null=True, blank=True)
    first_attempt_correct = models.BooleanField(null=True, blank=True)
    selected_option = models.ForeignKey(
        QuestionOption, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    first_attempted_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "question progress"
        constraints = [
            models.UniqueConstraint(fields=["user", "question"], name="unique_progress_per_user_question"),
            models.CheckConstraint(condition=Q(status__in=["attempted", "completed"]), name="progress_valid_status"),
            models.CheckConstraint(
                condition=Q(status="attempted") | Q(completed_at__isnull=False),
                name="completed_progress_has_timestamp",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "-updated_at"]),
        ]

    def __str__(self):
        return f"{self.user} · {self.question} · {self.status}"


class ActivityEvent(models.Model):
    class Type(models.TextChoices):
        ATTEMPTED = "attempted", "Opened a question"
        ANSWERED = "answered", "Answered an MCQ"
        COMPLETED = "completed", "Completed a question"
        AI_MESSAGE = "ai_message", "Asked ASK KAFKA"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_events")
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, blank=True, related_name="activity_events"
    )
    event_type = models.CharField(max_length=16, choices=Type.choices)
    is_correct = models.BooleanField(null=True, blank=True)  # set for ANSWERED events
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]

    def __str__(self):
        return f"{self.user} · {self.event_type} · {self.created_at:%Y-%m-%d %H:%M}"


class Submission(models.Model):
    """One "Submit" of code on a coding question.

    The code runs in the student's browser (never on the server); the browser
    reports the result. A sandboxed server-side runner can replace that later
    without changing this table.
    """

    class Language(models.TextChoices):
        PYTHON = "python", "Python"
        JAVASCRIPT = "javascript", "JavaScript"

    class Result(models.TextChoices):
        ACCEPTED = "accepted", "Accepted"
        WRONG_ANSWER = "wrong_answer", "Wrong answer"
        RUNTIME_ERROR = "runtime_error", "Runtime error"
        TIME_LIMIT = "time_limit", "Time limit exceeded"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="submissions")
    language = models.CharField(max_length=12, choices=Language.choices)
    code = models.TextField()
    result = models.CharField(max_length=16, choices=Result.choices)
    passed = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    runtime_ms = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    # After an accepted submission, on request: the AI's review of the code, and the student's
    # spoken/typed explanation of their approach with the AI's rating of it.
    review = models.JSONField(null=True, blank=True)
    explanation = models.TextField(blank=True)
    explanation_review = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "question", "-created_at"]),
            models.Index(fields=["user", "result", "created_at"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(passed__lte=models.F("total")), name="submission_passed_le_total"),
            models.CheckConstraint(
                condition=~Q(result="accepted") | Q(passed=models.F("total")), name="accepted_submission_passed_all"
            ),
        ]

    def __str__(self):
        return f"{self.user} · {self.question} · {self.result}"


class Revisit(models.Model):
    """
    Spaced repetition for a solved coding problem or understood Core CS question: it comes back
    after 3, 7, 21 and then every 60 days (1 day first if it was a struggle). Done again from
    memory → the next, longer gap; "I need another look" → back tomorrow, from the start.
    """

    INTERVALS = (3, 7, 21, 60)

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="revisits")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="revisits")
    stage = models.PositiveSmallIntegerField(default=0, help_text="How many revisits in a row went well.")
    due_on = models.DateField(help_text="In the student's own timezone.")
    last_reviewed_on = models.DateField(null=True, blank=True)
    review_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "question"], name="one_revisit_per_user_question")]
        indexes = [models.Index(fields=["user", "due_on"])]

    def __str__(self):
        return f"{self.user} · {self.question} · due {self.due_on}"

    @classmethod
    def interval(cls, stage: int) -> int:
        return cls.INTERVALS[min(stage, len(cls.INTERVALS) - 1)]
