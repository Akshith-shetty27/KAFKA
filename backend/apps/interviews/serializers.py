from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from apps.progress.models import Submission

from .models import InterviewStep, MockInterview


class StartSerializer(serializers.Serializer):
    length = serializers.ChoiceField(choices=MockInterview.Length.choices)
    plan_id = serializers.IntegerField(required=False, allow_null=True)


class AnswerSerializer(serializers.Serializer):
    answer = serializers.CharField(allow_blank=True, trim_whitespace=True)


class CodeSerializer(serializers.Serializer):
    language = serializers.ChoiceField(choices=Submission.Language.choices)
    code = serializers.CharField(max_length=20000, trim_whitespace=False)
    result = serializers.ChoiceField(choices=Submission.Result.choices)
    passed = serializers.IntegerField(min_value=0, max_value=1000)
    total = serializers.IntegerField(min_value=1, max_value=1000)


class StepSerializer(serializers.ModelSerializer):
    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    stage = serializers.CharField(read_only=True)
    question = serializers.SerializerMethodField()

    class Meta:
        model = InterviewStep
        fields = ["id", "order", "kind", "kind_label", "stage", "status", "prompt", "answer", "followup",
                  "followup_answer", "code", "language", "code_result", "question"]

    def get_question(self, step):
        q = step.question
        if q is None:
            return None
        out = {"slug": q.slug, "title": q.title, "difficulty": q.difficulty, "topic": q.topic.name,
               "answer_format": q.answer_format}
        if step.kind == InterviewStep.Kind.CODING and hasattr(q, "coding"):
            out["coding"] = {
                "examples": q.coding.examples, "constraints": q.coding.constraints, "judge": q.coding.judge,
                "time_complexity": q.coding.time_complexity, "space_complexity": q.coding.space_complexity,
            }
        # The model answer only once the interview is over (for reviewing the report).
        if self.context.get("completed") and step.kind == InterviewStep.Kind.CONCEPT:
            out["model_answer"] = q.explanation
        return out


class InterviewSerializer(serializers.ModelSerializer):
    length_label = serializers.CharField(source="get_length_display", read_only=True)
    score = serializers.SerializerMethodField()
    readiness = serializers.SerializerMethodField()
    step_count = serializers.IntegerField(read_only=True, default=None)
    answered_count = serializers.IntegerField(read_only=True, default=None)

    class Meta:
        model = MockInterview
        fields = ["id", "length", "length_label", "company", "role", "status", "deadline", "created_at",
                  "finished_at", "score", "readiness", "step_count", "answered_count"]

    def get_score(self, interview):
        return (interview.report or {}).get("score")

    def get_readiness(self, interview):
        return (interview.report or {}).get("readiness")


class InterviewDetailSerializer(InterviewSerializer):
    steps = serializers.SerializerMethodField()
    report = serializers.JSONField(read_only=True)
    server_time = serializers.SerializerMethodField()
    voices = serializers.SerializerMethodField()

    class Meta(InterviewSerializer.Meta):
        fields = InterviewSerializer.Meta.fields + ["steps", "report", "server_time", "voices"]

    def get_voices(self, interview):
        """The interviewer's natural voices, or [] when only the device's voice is available."""
        from . import speech

        return list(settings.TTS_VOICES) if speech.available() else []

    def get_steps(self, interview):
        steps = interview.steps.select_related("question__topic", "question__coding").order_by("order")
        completed = interview.status == MockInterview.Status.COMPLETED
        return StepSerializer(steps, many=True, context={"completed": completed}).data

    def get_server_time(self, interview):
        return timezone.now()
