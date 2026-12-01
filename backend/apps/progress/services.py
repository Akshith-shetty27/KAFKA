"""
Write-side progress logic. Every function takes the acting `user`
explicitly, so a request can only ever change its own records.
"""

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Question, QuestionOption, QuestionType

from .models import ActivityEvent, QuestionProgress, Revisit, Submission

Status = QuestionProgress.Status
Event = ActivityEvent.Type


def log_event(user, event_type, *, question=None, is_correct=None) -> ActivityEvent:
    return ActivityEvent.objects.create(user=user, event_type=event_type, question=question, is_correct=is_correct)


def local_day_start(user) -> datetime:
    """Midnight today in the user's timezone (as an aware datetime)."""
    tz = user.profile.tzinfo
    today = timezone.now().astimezone(tz).date()
    return datetime.combine(today, time.min, tzinfo=tz)


def record_attempt(user, question: Question) -> QuestionProgress:
    """The user opened / started a question.

    Creates the progress row on first visit. An `attempted` event is logged at
    most once per question per (local) day, so refreshing a page doesn't
    inflate daily activity.
    """
    now = timezone.now()
    progress, created = QuestionProgress.objects.get_or_create(
        user=user, question=question, defaults={"status": Status.ATTEMPTED, "first_attempted_at": now}
    )
    if not created:
        # Bump updated_at so "recently attempted" reflects the latest visit.
        QuestionProgress.objects.filter(pk=progress.pk).update(updated_at=now)
        progress.updated_at = now

    already_logged_today = ActivityEvent.objects.filter(
        user=user, question=question, event_type=Event.ATTEMPTED, created_at__gte=local_day_start(user)
    ).exists()
    if not already_logged_today:
        log_event(user, Event.ATTEMPTED, question=question)
    return progress


@dataclass(frozen=True)
class AnswerResult:
    is_correct: bool
    correct_option_id: int
    explanation: str
    progress: QuestionProgress


def submit_answer(user, question: Question, option_id: int) -> AnswerResult:
    """Grade an MCQ answer on the server.

    Status becomes `completed` the first time the user answers correctly.
    `first_attempt_correct` is fixed by the very first submission, so
    retrying can't rewrite the user's real accuracy.
    """
    if question.question_type != QuestionType.MCQ:
        raise ValidationError({"option_id": ["This question is not multiple choice."]})
    try:
        option = question.options.get(pk=option_id)
    except QuestionOption.DoesNotExist:
        raise ValidationError({"option_id": ["That option does not belong to this question."]})

    now = timezone.now()
    with transaction.atomic():
        # Lock the row so two quick submissions can't both count as "first".
        progress, _ = QuestionProgress.objects.select_for_update().get_or_create(
            user=user, question=question, defaults={"status": Status.ATTEMPTED, "first_attempted_at": now}
        )
        if progress.answer_count == 0:
            progress.first_attempt_correct = option.is_correct
        progress.answer_count += 1
        progress.is_correct = option.is_correct
        progress.selected_option = option
        newly_completed = option.is_correct and progress.status != Status.COMPLETED
        if newly_completed:
            progress.status = Status.COMPLETED
            progress.completed_at = now
        progress.save()

        log_event(user, Event.ANSWERED, question=question, is_correct=option.is_correct)
        if newly_completed:
            log_event(user, Event.COMPLETED, question=question)
    progress.plan_ticks = _tick_plans(user, question) if newly_completed else []

    correct = question.options.get(is_correct=True)
    return AnswerResult(
        is_correct=option.is_correct,
        correct_option_id=correct.pk,
        explanation=question.explanation,
        progress=progress,
    )


def mark_completed(user, question: Question) -> QuestionProgress:
    """Coding and concept questions are completed by the student's own judgement."""
    if question.question_type == QuestionType.MCQ:
        raise ValidationError({"status": ["Multiple-choice questions are completed by answering them correctly."]})

    now = timezone.now()
    with transaction.atomic():
        progress, _ = QuestionProgress.objects.select_for_update().get_or_create(
            user=user, question=question, defaults={"first_attempted_at": now}
        )
        if progress.status != Status.COMPLETED:
            progress.status = Status.COMPLETED
            progress.completed_at = now
            progress.save()
            log_event(user, Event.COMPLETED, question=question)
            schedule_revisit(user, question)
            progress.plan_ticks = _tick_plans(user, question)
    return progress


def _tick_plans(user, question) -> list[dict]:
    """Study-plan items this completion ticked off (see prep.services.tick_plan_items)."""
    from apps.prep.services import tick_plan_items

    return tick_plan_items(user, question)


def reset_progress(user, question: Question) -> None:
    """Forget the user's state on a question (and its revisit schedule). History (events) is kept."""
    QuestionProgress.objects.filter(user=user, question=question).delete()
    Revisit.objects.filter(user=user, question=question).delete()


# --- revisits (spaced repetition) -----------------------------------------------------------------

REVISIT_TYPES = (QuestionType.CODING, QuestionType.CONCEPT)


def local_today(user):
    return timezone.now().astimezone(user.profile.tzinfo).date()


def schedule_revisit(user, question: Question) -> Revisit | None:
    """First solve: the question comes back in 3 days — or tomorrow if it took two or more failed tries."""
    if question.question_type not in REVISIT_TYPES:
        return None
    failed = Submission.objects.filter(user=user, question=question).exclude(result=Submission.Result.ACCEPTED).count()
    days = 1 if failed >= 2 else Revisit.interval(0)
    revisit, _ = Revisit.objects.update_or_create(
        user=user, question=question, defaults={"stage": 0, "due_on": local_today(user) + timedelta(days=days)}
    )
    return revisit


def complete_revisit(user, question: Question, *, remembered: bool) -> Revisit:
    """A due revisit was done: remembered → next, longer gap; not → back tomorrow, from the start."""
    revisit = Revisit.objects.filter(user=user, question=question).first()
    today = local_today(user)
    if revisit is None or revisit.due_on > today:
        raise ValidationError("This question isn't due for a revisit yet.")
    if remembered:
        revisit.stage += 1
        revisit.due_on = today + timedelta(days=Revisit.interval(revisit.stage))
    else:
        revisit.stage = 0
        revisit.due_on = today + timedelta(days=1)
    revisit.last_reviewed_on = today
    revisit.review_count += 1
    revisit.save()
    return revisit


@dataclass
class SubmissionResult:
    submission: Submission
    progress: QuestionProgress | None
    first_solve: bool  # this submission completed the question
    revisit: Revisit | None = None  # set when it completed a due revisit


def record_submission(user, question: Question, *, language, code, result, passed, total, runtime_ms=None):
    """Store a "Submit" of code; an accepted one completes the question.

    `total` must be the problem's full test count and "accepted" must mean all
    of them passed — the browser can't submit a partial run as a solve.
    """
    if question.question_type != QuestionType.CODING or not hasattr(question, "coding"):
        raise ValidationError({"question": ["Only coding questions take code submissions."]})
    expected_total = len(question.coding.judge.get("cases", []))
    if total != expected_total:
        # Usually a page opened before the problem's tests were updated: its browser ran the old set.
        raise ValidationError({"total": [
            "This problem's tests were updated after you opened it. Reload the page and submit again."
        ]})
    if passed > total:
        raise ValidationError({"passed": ["Can't pass more tests than there are."]})
    if (result == Submission.Result.ACCEPTED) != (passed == total):
        raise ValidationError({"result": ["Accepted means every test passed."]})

    with transaction.atomic():
        submission = Submission.objects.create(
            user=user, question=question, language=language, code=code, result=result,
            passed=passed, total=total, runtime_ms=runtime_ms,
        )
        progress = QuestionProgress.objects.filter(user=user, question=question).first()
        first_solve = False
        revisit = None
        if result == Submission.Result.ACCEPTED and (progress is None or progress.status != Status.COMPLETED):
            progress = mark_completed(user, question)
            first_solve = True
        elif result == Submission.Result.ACCEPTED:
            # Solved again from memory while it was due: that's a successful revisit.
            due = Revisit.objects.filter(user=user, question=question, due_on__lte=local_today(user)).exists()
            if due:
                revisit = complete_revisit(user, question, remembered=True)
    return SubmissionResult(submission=submission, progress=progress, first_solve=first_solve, revisit=revisit)
