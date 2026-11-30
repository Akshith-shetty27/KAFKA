from rest_framework import serializers

from apps.catalog.serializers import ProgressStateSerializer, QuestionSummarySerializer, TopicSerializer

from .models import QuestionProgress, Submission


class AnswerInputSerializer(serializers.Serializer):
    option_id = serializers.IntegerField(min_value=1)


class ProgressUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[QuestionProgress.Status.COMPLETED])


class AnswerResultSerializer(serializers.Serializer):
    is_correct = serializers.BooleanField()
    correct_option_id = serializers.IntegerField()
    explanation = serializers.CharField()
    progress = ProgressStateSerializer()


class ActivityQuerySerializer(serializers.Serializer):
    days = serializers.ChoiceField(choices=[7, 14, 30, 90, 365], default=7)


class RecentQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=50, default=10)


class RecentProgressSerializer(serializers.ModelSerializer):
    question = serializers.SerializerMethodField()

    class Meta:
        model = QuestionProgress
        fields = ["question", "status", "is_correct", "updated_at", "completed_at"]

    def get_question(self, progress):
        question = progress.question
        question.user_status = progress.status  # summary serializer reads this
        return QuestionSummarySerializer(question).data


class PlanItemSerializer(serializers.Serializer):
    question = QuestionSummarySerializer()
    done = serializers.BooleanField()


class PlanSerializer(serializers.Serializer):
    date = serializers.DateField()
    daily_goal = serializers.IntegerField()
    completed_today = serializers.IntegerField()
    items = PlanItemSerializer(many=True)
    recommended_topics = TopicSerializer(many=True)


class HeatmapQuerySerializer(serializers.Serializer):
    days = serializers.IntegerField(min_value=7, max_value=371, default=365)


class SubmissionInputSerializer(serializers.Serializer):
    """What the browser ran and how it went (the code runs client-side)."""

    language = serializers.ChoiceField(choices=Submission.Language.choices)
    code = serializers.CharField(max_length=20000, trim_whitespace=False)
    result = serializers.ChoiceField(choices=Submission.Result.choices)
    passed = serializers.IntegerField(min_value=0, max_value=1000)
    total = serializers.IntegerField(min_value=1, max_value=1000)
    runtime_ms = serializers.FloatField(min_value=0, max_value=600000, required=False, allow_null=True)


class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = ["id", "language", "code", "result", "passed", "total", "runtime_ms", "created_at",
                  "review", "explanation", "explanation_review"]


class ExplanationInputSerializer(serializers.Serializer):
    explanation = serializers.CharField(trim_whitespace=True, allow_blank=True)


class RevisitInputSerializer(serializers.Serializer):
    remembered = serializers.BooleanField()


class RevisitItemSerializer(serializers.Serializer):
    question = QuestionSummarySerializer()
    due = serializers.BooleanField()
    due_on = serializers.CharField()
    days_until = serializers.IntegerField()
    stage = serializers.IntegerField()
    review_count = serializers.IntegerField()
    last_reviewed_on = serializers.CharField(allow_null=True)


class RevisitsSerializer(serializers.Serializer):
    today = serializers.CharField()
    due_count = serializers.IntegerField()
    due = RevisitItemSerializer(many=True)
    upcoming_week = serializers.IntegerField()
    next_due_on = serializers.DateField(allow_null=True)
    total = serializers.IntegerField()
