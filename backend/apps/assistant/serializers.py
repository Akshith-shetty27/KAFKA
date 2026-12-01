from rest_framework import serializers

from apps.catalog.serializers import CategoryRefSerializer

from .models import Conversation, Message, Mode


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "mode", "hint_level", "status", "created_at"]


class QuestionRefSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    question_type = serializers.CharField()
    category = serializers.SerializerMethodField()

    def get_category(self, question):
        return CategoryRefSerializer(question.topic.category).data


class ConversationSerializer(serializers.ModelSerializer):
    question = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ["id", "title", "question", "created_at", "updated_at", "last_message"]

    def get_question(self, conv):
        return QuestionRefSerializer(conv.question).data if conv.question else None

    def get_last_message(self, conv):
        last = getattr(conv, "_last_message", None)
        if last is None:
            return None
        return {"role": last.role, "preview": last.content[:140], "created_at": last.created_at}


class ConversationDetailSerializer(ConversationSerializer):
    """Context must provide `messages` and `capabilities`."""

    messages = serializers.SerializerMethodField()
    capabilities = serializers.SerializerMethodField()

    class Meta(ConversationSerializer.Meta):
        fields = ConversationSerializer.Meta.fields + ["messages", "capabilities"]

    def get_messages(self, conv):
        return MessageSerializer(self.context["messages"], many=True).data

    def get_capabilities(self, conv):
        return self.context["capabilities"]


class ConversationCreateSerializer(serializers.Serializer):
    question_slug = serializers.SlugField(required=False, allow_blank=True)
    # e.g. "Mock interview · HR round" when a study plan starts a mock interview.
    title = serializers.CharField(required=False, allow_blank=True, max_length=60)


class ConversationFilterSerializer(serializers.Serializer):
    question = serializers.SlugField(required=False)


class SendMessageSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=4000, trim_whitespace=True)
    mode = serializers.ChoiceField(choices=Mode.values, default=Mode.CHAT)
    hint_level = serializers.IntegerField(min_value=1, max_value=3, required=False, allow_null=True)

    def validate(self, attrs):
        if attrs["mode"] == Mode.HINT and not attrs.get("hint_level"):
            attrs["hint_level"] = 1
        return attrs


class AnswerCheckSerializer(serializers.Serializer):
    """A practice answer to check. Length limits come from settings (checked in the view)."""

    answer = serializers.CharField(trim_whitespace=True, allow_blank=True)


class TranscribeSerializer(serializers.Serializer):
    """A voice recording (multipart field `audio`) and, optionally, the question it answers."""

    audio = serializers.FileField()
    question = serializers.SlugField(required=False, allow_blank=True)


# --- Practise with AI --------------------------------------------------------------------------

class PracticeGenerateSerializer(serializers.Serializer):
    category = serializers.SlugField()
    topic = serializers.SlugField(required=False, allow_blank=True, default="")
    pattern = serializers.SlugField(required=False, allow_blank=True, default="")
    difficulty = serializers.ChoiceField(choices=["", "easy", "medium", "hard"], required=False, default="")
    kind = serializers.ChoiceField(choices=["", "mcq", "concept"], required=False, default="")


class PracticeAnswerSerializer(serializers.Serializer):
    option = serializers.CharField(max_length=1)


class PracticeReviewSerializer(serializers.Serializer):
    """A concept answer (`answer`) or a coding solution (`code` + `language`)."""

    answer = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    code = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False)
    language = serializers.ChoiceField(choices=["python", "javascript"], required=False, default="python")


def practice_payload(pq) -> dict:
    """A practice question as the page needs it. The MCQ answer key is only included once answered."""
    from .practice import mcq_result, names_for

    names = names_for(pq)
    extra = pq.extra or {}
    data = {
        "id": pq.id,
        "source": pq.source,
        "category": {"slug": pq.category, "name": names["category"]},
        "topic": {"slug": pq.topic, "name": names["topic"]} if pq.topic else None,
        "pattern": {"slug": pq.pattern, "name": names["pattern"]} if pq.pattern else None,
        "question_type": pq.question_type,
        "answer_format": pq.answer_format,
        "difficulty": pq.difficulty,
        "title": pq.title,
        "statement": pq.statement,
        "options": [{"id": label, "label": label, "text": text} for label, text in zip("ABCDEF", pq.options)],
        "result": mcq_result(pq),
        "review": pq.review,
        "created_at": pq.created_at,
    }
    if pq.question_type == "concept":
        data["model_answer"] = pq.explanation
    if pq.question_type == "coding":
        data.update(
            examples=extra.get("examples", []),
            constraints=extra.get("constraints", []),
            hints=extra.get("hints", []),
            judge=extra.get("judge"),
            model_answer=pq.explanation,
            solution=extra.get("solution", {}),
            time_complexity=extra.get("time_complexity", ""),
            space_complexity=extra.get("space_complexity", ""),
        )
    return data
