"""
The interviewer's voice: Groq Orpheus text-to-speech, cached on disk.

Only an interview's own questions are ever spoken (the text is built here
from the step, never sent by the browser), so the endpoint can't be used to
turn arbitrary text into speech on our quota.

Audio is cached by (model, voice, text): the warm-up, the question-bank
questions and the coding introductions are synthesised once and reused for
every student; only the AI's follow-up questions need new requests. When
synthesis isn't possible (offline provider, free-tier limit, network), the
caller answers 503 and the browser falls back to the device's own voice.
"""

import hashlib
import re

from django.conf import settings

from apps.assistant.llm import LLMError, get_provider

from .models import InterviewStep

PARTS = ("prompt", "followup")


def speakable(markdown: str) -> str:
    """Markdown → plain sentences for speech, trimmed to TTS_MAX_CHARS at a sentence boundary."""
    text = re.sub(r"```.*?```", " ", markdown or "", flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.M)
    text = re.sub(r"[`*_>#|]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    limit = settings.TTS_MAX_CHARS
    if len(text) > limit:
        cut = text[:limit]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        text = cut[: end + 1] if end > limit // 2 else cut
    return text


def spoken_text(step: InterviewStep, part: str) -> str:
    if part == "followup":
        return speakable(step.followup)
    if step.question is not None and step.question.answer_format == "sql":
        return (f"Here's a SQL question: {step.question.title}. The tables and an example are on your screen. "
                "Write the query, and tell me how it works.")
    if step.kind == InterviewStep.Kind.CODING:
        title = step.question.title if step.question else "this problem"
        return (f"Here's a coding problem: {title}. Read it, think about the edge cases, and solve it in the editor. "
                "Talk me through your approach when you're done.")
    return speakable(step.prompt)


def voice_or_default(voice: str | None) -> str:
    return voice if voice in settings.TTS_VOICES else settings.TTS_VOICES[0]


def available() -> bool:
    provider = get_provider()
    return bool(getattr(provider, "supports_speech", False)) and provider.configured


def synthesize(text: str, voice: str) -> bytes:
    """WAV bytes for `text`, from the cache or a fresh Groq request (then cached). Raises LLMError."""
    if not text:
        raise LLMError("Nothing to say.", retryable=False)
    if not available():
        raise LLMError("The interviewer's voice isn't available with the current AI provider.", retryable=False)
    key = hashlib.sha256(f"{settings.TTS_MODEL}|{voice}|{text}".encode()).hexdigest()
    path = settings.TTS_CACHE_DIR / key[:2] / f"{key}.wav"
    if path.exists():
        return path.read_bytes()
    audio = get_provider().speak(text=text, voice=voice, model=settings.TTS_MODEL)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(audio)
    tmp.replace(path)  # atomic: a half-written file is never served
    return audio
