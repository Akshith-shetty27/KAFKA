"""
ASK KAFKA conversation history.

A Conversation may be tied to a question (opened from a question page) or be
a general chat. Messages are stored in full; only the recent ones are sent to
the model (see services.build_history).
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.catalog.models import Question
from apps.core.models import TimeStampedModel


class Mode(models.TextChoices):
    CHAT = "chat", "Chat"
    HINT = "hint", "Hint"
    EXPLAIN = "explain", "Explain the solution"
    REVIEW = "review", "Review my answer"


class Conversation(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, blank=True, related_name="conversations"
    )
    title = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["user", "-updated_at"])]

    def __str__(self):
        return self.title or f"Conversation {self.pk}"


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "Student"
        ASSISTANT = "assistant", "ASK KAFKA"

    class Status(models.TextChoices):
        COMPLETE = "complete", "Complete"
        INCOMPLETE = "incomplete", "Incomplete"  # stream stopped early or hit the token limit
        ERROR = "error", "Error"
        REFUSED = "refused", "Declined"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField(blank=True)
    # What the student asked for (user messages only).
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.CHAT)
    hint_level = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.COMPLETE)
    # Bookkeeping for assistant messages (cost tracking, debugging).
    provider = models.CharField(max_length=32, blank=True)
    model = models.CharField(max_length=64, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    cache_read_tokens = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["conversation", "created_at"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(hint_level__isnull=True) | Q(hint_level__gte=1, hint_level__lte=3),
                name="message_hint_level_1_to_3",
            ),
        ]

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"


class PracticeQuestion(models.Model):
    """
    A question made for one student on request ("Practise with AI"), outside
    the fixed bank. Aptitude questions come from the same exact-arithmetic
    generators as the bank (correct by construction); everything else is
    written by the AI. Kept per user (the most recent ones only) so a page
    refresh doesn't lose the question and the AI can avoid repeating itself.
    """

    class Source(models.TextChoices):
        GENERATOR = "generator", "Generated (checked arithmetic)"
        AI = "ai", "Written by AI"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_questions")
    source = models.CharField(max_length=10, choices=Source.choices)
    category = models.SlugField(max_length=60)
    topic = models.SlugField(max_length=80, blank=True)
    pattern = models.SlugField(max_length=60, blank=True)
    question_type = models.CharField(max_length=10)  # catalog QuestionType values
    answer_format = models.CharField(max_length=10, default="text")
    difficulty = models.CharField(max_length=10)
    title = models.CharField(max_length=200)
    statement = models.TextField()
    options = models.JSONField(default=list, blank=True)  # MCQ option texts, in A–D order
    answer = models.CharField(max_length=1, blank=True)  # MCQ: correct label (never sent before answering)
    explanation = models.TextField(blank=True)  # MCQ explanation / model answer / coding approach
    extra = models.JSONField(default=dict, blank=True)  # coding: examples, constraints, hints, starter, solution…
    # The student's attempt (latest).
    selected = models.CharField(max_length=1, blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    review = models.JSONField(null=True, blank=True)
    model = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    KEEP_PER_USER = 100

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "-created_at"])]

    def __str__(self):
        return f"{self.user_id}: {self.title}"
