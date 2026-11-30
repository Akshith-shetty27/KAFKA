"""
Mock interview flow.

    start_interview()  pick the questions (preferring ones the student hasn't
                       completed; a study plan narrows them to that company's
                       topics) → MockInterview with ordered steps
    answer_step()      a spoken/typed answer; Core CS answers get one AI follow-up
    submit_code()      a coding step's solution (judged in the browser); the
                       interviewer then asks about complexity
    answer_followup(), skip_step()
    finish()           mark what's left as skipped, then write the report card

The interview never stalls on the AI: if a follow-up can't be generated, a
generic one is used; if the report fails, the interview is still finished and
the report can be retried.
"""

import logging
import random
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.assistant.llm import LLMError, get_provider
from apps.catalog.models import QuestionType, Topic
from apps.catalog.selectors import published_questions
from apps.progress.models import QuestionProgress

from . import content, prompts
from .models import InterviewStep, MockInterview

logger = logging.getLogger(__name__)
Kind = InterviewStep.Kind
GRACE = timedelta(minutes=2)  # answers that arrive just after the clock runs out still count
GENERIC_FOLLOWUP = "Can you give me a concrete example of that, and say where it matters in a real system?"


# --- picking questions ----------------------------------------------------------------------

def _plan_topic_ids(plan, track):
    if plan is None:
        return []
    return list(Topic.objects.filter(plan_items__phase__plan=plan, category__slug=track).values_list("id", flat=True).distinct())


def _pick(user, qs, count, topic_ids, rng):
    """`count` questions from `qs`: the plan's topics first, then anything; unfinished ones first."""
    done = set(QuestionProgress.objects.filter(user=user, status="completed").values_list("question_id", flat=True))
    pools = []
    if topic_ids:
        pools.append(list(qs.filter(topic_id__in=topic_ids)))
    pools.append(list(qs))
    chosen = []
    for pool in pools:
        rng.shuffle(pool)
        pool.sort(key=lambda q: q.id in done)  # stable: unfinished first, random within each group
        for q in pool:
            if len(chosen) == count:
                return chosen
            if q not in chosen:
                chosen.append(q)
    return chosen


def _by_level(user, base, difficulties, topic_ids, rng, *, spread_topics=False):
    """One question per requested difficulty (fresher levels only). Falls back to the other fresher
    level when one runs out; with spread_topics, each question comes from a different subject."""
    done = list(QuestionProgress.objects.filter(user=user, status="completed").values_list("question_id", flat=True))
    chosen, used_topics = [], set()
    for difficulty in difficulties:
        for level in (difficulty, *[lv for lv in content.FRESHER_LEVELS if lv != difficulty]):
            qs = base.filter(difficulty=level).exclude(pk__in=[q.pk for q in chosen])
            fresh = qs.exclude(pk__in=done)
            # Preference: unfinished + new subject → unfinished → new subject → anything.
            pools = [fresh.exclude(topic_id__in=used_topics), fresh, qs.exclude(topic_id__in=used_topics), qs]
            if not spread_topics:
                pools = [fresh, qs]
            pick = next((p for p in (_pick(user, pool, 1, topic_ids, rng) for pool in pools) if p), [])
            if pick:
                chosen += pick
                used_topics.add(pick[0].topic_id)
                break
    return chosen


def pick_coding(user, difficulties, topic_ids, rng):
    # Function problems only: "design a class" problems (LRU cache, …) are beyond a fresher round.
    base = (published_questions().filter(question_type=QuestionType.CODING).exclude(coding__judge={})
            .exclude(coding__judge__kind="design"))
    return _by_level(user, base, difficulties, topic_ids, rng)


def pick_concepts(user, difficulties, topic_ids, rng):
    base = published_questions().filter(question_type=QuestionType.CONCEPT, topic__category__slug="core-cs")
    return _by_level(user, base, difficulties, topic_ids, rng, spread_topics=True)


def hr_questions(plan, count, rng):
    """Behavioural questions: shaped by the company's researched interviews when a plan is chosen."""
    if plan is not None and plan.company:
        provider = get_provider()
        if provider.configured and plan.research:
            try:
                data, _ = provider.complete_json(
                    system=prompts.HR_SYSTEM,
                    prompt=prompts.hr_prompt(company=plan.company, role=plan.role, research=plan.research, count=count),
                    schema=prompts.hr_schema(), name="hr_questions",
                    max_tokens=settings.INTERVIEW_HR_MAX_TOKENS, effort="low",
                )
                questions = [q.strip() for q in data.get("questions", []) if isinstance(q, str) and q.strip()]
                if len(questions) >= count:
                    return [q[:500] for q in questions[:count]]
            except LLMError as exc:
                logger.warning("Tailored HR questions failed, using the bank: %s", exc)
        tailored = [content.HR_COMPANY.format(company=plan.company)]
        return (tailored + rng.sample(content.HR_BANK, count))[:count]
    return rng.sample(content.HR_BANK, count)


# --- starting ---------------------------------------------------------------------------------

def start_interview(user, *, length: str, plan=None, rng=None) -> MockInterview:
    rng = rng or random.Random()
    shape = content.STRUCTURE[length]
    coding = pick_coding(user, shape["coding"], _plan_topic_ids(plan, "coding"), rng)
    concepts = pick_concepts(user, shape["concept"], _plan_topic_ids(plan, "core-cs"), rng)
    if not coding or not concepts:
        raise ValidationError("There aren't enough questions to build an interview yet.")
    hr = hr_questions(plan, shape["hr"], rng)

    company = plan.company if plan else ""
    role = plan.role if plan else ""
    warmup = content.WARMUP_COMPANY.format(company=company, role=role) if company else content.WARMUP

    with transaction.atomic():
        interview = MockInterview.objects.create(
            user=user, length=length, plan=plan, company=company, role=role,
            deadline=timezone.now() + timedelta(minutes=shape["minutes"]),
        )
        steps = [(Kind.WARMUP, None, warmup)]
        steps += [(Kind.CODING, q, q.statement) for q in coding]
        steps += [(Kind.CONCEPT, q, q.statement) for q in concepts]
        steps += [(Kind.HR, None, text) for text in hr]
        InterviewStep.objects.bulk_create([
            InterviewStep(interview=interview, order=i, kind=kind, question=q, prompt=prompt)
            for i, (kind, q, prompt) in enumerate(steps, start=1)
        ])
    return interview


# --- answering ----------------------------------------------------------------------------------

def _check_open(step: InterviewStep, expected_stage: str):
    interview = step.interview
    if interview.status != MockInterview.Status.IN_PROGRESS:
        raise ValidationError("This interview has already finished.")
    if timezone.now() > interview.deadline + GRACE:
        raise ValidationError("Time's up — finish the interview to see your report.")
    if step.stage != expected_stage:
        raise ValidationError("This question has already been answered.")


def _clean(text: str, field: str = "answer") -> str:
    text = (text or "").strip()
    if not text:
        raise ValidationError({field: ["Say or type an answer first (or skip the question)."]})
    return text[: settings.INTERVIEW_ANSWER_MAX_CHARS]


def _concept_followup(step: InterviewStep) -> tuple[str, dict | None]:
    q = step.question
    provider = get_provider()
    if q is None or not provider.configured:
        return GENERIC_FOLLOWUP, None
    try:
        data, _ = provider.complete_json(
            system=prompts.FOLLOWUP_SYSTEM,
            prompt=prompts.followup_prompt(
                title=q.title, statement=q.statement, model_answer=q.explanation, answer=step.answer,
                reference_query=next((s.code for s in q.solutions.all() if s.language == "sql"), "")
                if q.answer_format == "sql" else "",
            ),
            schema=prompts.followup_schema(), name="interview_followup",
            max_tokens=settings.INTERVIEW_FOLLOWUP_MAX_TOKENS, effort="low",
        )
    except LLMError as exc:
        logger.warning("Interview follow-up failed, using a generic one: %s", exc)
        return GENERIC_FOLLOWUP, None
    followup = str(data.get("followup") or "").strip()[:500] or GENERIC_FOLLOWUP
    try:
        score = max(0, min(10, int(data.get("score"))))
    except (TypeError, ValueError):
        score = None
    return followup, {"score": score, "notes": str(data.get("notes") or "")[:600]}


def answer_step(step: InterviewStep, answer: str) -> InterviewStep:
    _check_open(step, "answer")
    if step.kind == Kind.CODING:
        raise ValidationError("Submit your code for this question.")
    step.answer = _clean(answer)
    if step.kind == Kind.CONCEPT:
        step.followup, step.notes = _concept_followup(step)
    else:  # warm-up and HR: no follow-up; judged in the report
        step.status = InterviewStep.Status.ANSWERED
        step.answered_at = timezone.now()
    step.save()
    return step


def submit_code(step: InterviewStep, *, language, code, result, passed, total) -> InterviewStep:
    _check_open(step, "answer")
    if step.kind != Kind.CODING:
        raise ValidationError("This question takes a spoken or written answer.")
    step.code = _clean(code, "code")[:20000]
    step.language = language
    step.code_result = {"result": result, "passed": passed, "total": total}
    step.followup = content.CODING_FOLLOWUP if result == "accepted" else content.CODING_UNSOLVED_FOLLOWUP
    step.save()
    return step


def answer_followup(step: InterviewStep, answer: str) -> InterviewStep:
    _check_open(step, "followup")
    step.followup_answer = _clean(answer)
    step.status = InterviewStep.Status.ANSWERED
    step.answered_at = timezone.now()
    step.save()
    return step


def skip_step(step: InterviewStep) -> InterviewStep:
    if step.stage == "done":
        raise ValidationError("This question has already been answered.")
    _check_open(step, step.stage)
    step.status = InterviewStep.Status.SKIPPED
    step.answered_at = timezone.now()
    step.save()
    return step


# --- finishing and the report ---------------------------------------------------------------

def finish(interview: MockInterview) -> MockInterview:
    """End the sitting (remaining questions count as skipped) and write the report."""
    if interview.status != MockInterview.Status.COMPLETED:
        interview.steps.filter(status=InterviewStep.Status.PENDING).exclude(
            Q(answer__gt="") | Q(code_result__isnull=False)
        ).update(status=InterviewStep.Status.SKIPPED)
        # Answered but the follow-up wasn't: the step still counts as answered.
        interview.steps.filter(status=InterviewStep.Status.PENDING).update(status=InterviewStep.Status.ANSWERED)
        interview.status = MockInterview.Status.COMPLETED
        interview.finished_at = timezone.now()
        interview.save(update_fields=["status", "finished_at", "updated_at"])
    if interview.report is None:
        write_report(interview)
    return interview


def _clamp(value, lo, hi, default=0):
    try:
        return max(lo, min(hi, int(value)))
    except (TypeError, ValueError):
        return default


def validate_report(data: dict, steps) -> dict:
    orders = {s.order: s for s in steps}
    summary = str(data.get("summary") or "").strip()
    if not summary or data.get("readiness") not in prompts.READINESS:
        raise LLMError("KAFKA returned an incomplete report. Please try again.", retryable=True, detail="bad report")
    by_order = {}
    for item in data.get("steps") or []:
        if isinstance(item, dict) and item.get("order") in orders:
            by_order[item["order"]] = {"score": _clamp(item.get("score"), 0, 10), "feedback": str(item.get("feedback") or "")[:500]}
    kinds = {s.kind for s in steps}
    rounds = [
        {"kind": r["kind"], "score": _clamp(r.get("score"), 0, 10), "comment": str(r.get("comment") or "")[:300]}
        for r in (data.get("rounds") or []) if isinstance(r, dict) and r.get("kind") in kinds
    ]
    for s in steps:  # a skipped step always scores 0, whatever the model said
        entry = by_order.setdefault(s.order, {"score": 0, "feedback": ""})
        if s.status == InterviewStep.Status.SKIPPED:
            entry["score"] = 0
            entry["feedback"] = entry["feedback"] or "Skipped."

    def strings(key):
        return [str(x).strip()[:300] for x in (data.get(key) or []) if isinstance(x, str) and x.strip()][:4]

    return {
        "score": _clamp(data.get("score"), 0, 100),
        "readiness": data["readiness"],
        "summary": summary[:800],
        "rounds": rounds,
        "steps": [{"order": o, **by_order[o]} for o in sorted(by_order)],
        "strengths": strings("strengths"),
        "improvements": strings("improvements"),
    }


def write_report(interview: MockInterview) -> dict:
    steps = list(interview.steps.select_related("question__coding").order_by("order"))
    if not any(s.status == InterviewStep.Status.ANSWERED for s in steps):
        report = {
            "score": 0, "readiness": "not_yet",
            "summary": "Every question was skipped, so there's nothing to assess yet. Try again when you have time for a full sitting.",
            "rounds": [], "steps": [{"order": s.order, "score": 0, "feedback": "Skipped."} for s in steps],
            "strengths": [], "improvements": [],
        }
        interview.report, interview.model = report, ""
        interview.save(update_fields=["report", "model", "updated_at"])
        return report
    provider = get_provider()
    if not provider.configured:
        raise LLMError("ASK KAFKA isn't configured yet (no API key on the server).", retryable=False)
    data, result = provider.complete_json(
        system=prompts.REPORT_SYSTEM, prompt=prompts.report_prompt(interview, steps), schema=prompts.report_schema(),
        name="interview_report", max_tokens=settings.INTERVIEW_REPORT_MAX_TOKENS, effort="low", patient=True,
    )
    report = validate_report(data, steps)
    interview.report, interview.model = report, result.model
    interview.save(update_fields=["report", "model", "updated_at"])
    return report


# --- reads ---------------------------------------------------------------------------------------

def my_interviews(user):
    return MockInterview.objects.filter(user=user).annotate(
        step_count=Count("steps"), answered_count=Count("steps", filter=Q(steps__status="answered")),
    )

