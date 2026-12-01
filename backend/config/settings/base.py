"""
Settings shared by every environment.

Environment-specific values (secrets, hosts, database URL) are read from
environment variables, which in development come from `backend/.env`.
See `.env.example` for the full list.
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
]

LOCAL_APPS = [
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.progress",
    "apps.assistant",
    "apps.prep",
    "apps.interviews",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# Custom user model (email login). Must be set before the first migration.
AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # must run before CommonMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database — PostgreSQL via DATABASE_URL
# ---------------------------------------------------------------------------

DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Passwords & i18n
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"  # stored in UTC; per-user timezone lives on the profile
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    # Secure by default: every endpoint requires a valid token unless it
    # explicitly opts out with AllowAny.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    # Throttling only applies to views that declare a `throttle_scope`.
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "auth": env("AUTH_RATE", default="20/min"),  # login / register (brute-force guard)
        "auth_refresh": env("AUTH_REFRESH_RATE", default="60/min"),
        "assistant": env("ASSISTANT_RATE", default="40/hour"),
        "prep_plan": env("PREP_PLAN_RATE", default="10/hour"),  # study-plan generation (research + plan call)
        "prep_lesson": env("PREP_LESSON_RATE", default="30/hour"),  # a plan item's notes + quiz, on first open
        "answer_check": env("ANSWER_CHECK_RATE", default="60/hour"),  # AI feedback on a typed/spoken practice answer
        "transcribe": env("TRANSCRIBE_RATE", default="60/hour"),  # voice answer → text (Whisper)
        "submission": env("SUBMISSION_RATE", default="300/hour"),  # coding "Submit" (results stored)
        "interview_start": env("INTERVIEW_START_RATE", default="10/day"),  # a mock interview ≈ 10–20k AI tokens
        "interview_answer": env("INTERVIEW_ANSWER_RATE", default="120/hour"),
        "interview_speech": env("INTERVIEW_SPEECH_RATE", default="200/hour"),  # interviewer voice (cached audio is free)
        "code_review": env("CODE_REVIEW_RATE", default="40/hour"),  # AI review / explanation rating after Accepted
        "practice_generate": env("PRACTICE_GENERATE_RATE", default="60/hour"),  # Practise with AI: a new question
    },
}

# ---------------------------------------------------------------------------
# JWT (djangorestframework-simplejwt)
# ---------------------------------------------------------------------------

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=10)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_DAYS", default=7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# Refresh-token cookie (see docs/ARCHITECTURE.md §5)
REFRESH_COOKIE_NAME = "kafka_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth/"
REFRESH_COOKIE_SAMESITE = "Lax"
REFRESH_COOKIE_SECURE = not DEBUG

# ---------------------------------------------------------------------------
# CORS — only needed when the SPA is served from a different origin than the
# API (production). In development the Vite proxy makes requests same-origin.
# ---------------------------------------------------------------------------

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = True  # the refresh cookie must be sent cross-origin

# ---------------------------------------------------------------------------
# LLM provider (ASK KAFKA). Keys never leave the backend.
# ---------------------------------------------------------------------------

# Provider: "groq" (default; free tier, GPT-OSS 120B) | "anthropic" (paid) | "fake" (offline demo).
# Credentials: GROQ_API_KEY / ANTHROPIC_API_KEY, read by each SDK from the environment.
LLM_PROVIDER = env("LLM_PROVIDER", default="groq")
LLM_MODEL = env("LLM_MODEL", default="")  # empty → provider default (see apps/assistant/llm/registry.py)
LLM_EFFORT = env("LLM_EFFORT", default="medium")  # reasoning depth: low | medium | high
LLM_MAX_TOKENS = env.int("LLM_MAX_TOKENS", default=0)  # per reply incl. reasoning; 0 → provider default
LLM_TIMEOUT = env.float("LLM_TIMEOUT", default=60.0)
LLM_HISTORY_MESSAGES = env.int("LLM_HISTORY_MESSAGES", default=10)  # recent messages sent with each request
LLM_HISTORY_CHARS = env.int("LLM_HISTORY_CHARS", default=12000)  # ≈3k tokens; keeps requests within rate limits
LLM_FAKE_DELAY = env.float("LLM_FAKE_DELAY", default=0.02)  # seconds between fake tokens (shows streaming)

# Study plans (apps.prep). The pasted job description is trimmed before it is
# sent so prompt + reply fit Groq's free-tier per-minute token budget.
PREP_JD_MIN_CHARS = env.int("PREP_JD_MIN_CHARS", default=200)
PREP_JD_MAX_CHARS = env.int("PREP_JD_MAX_CHARS", default=15000)  # longest paste accepted
PREP_JD_PROMPT_CHARS = env.int("PREP_JD_PROMPT_CHARS", default=5000)  # ≈1.3k tokens sent to the model
# Groq's free tier refuses any request whose prompt + reply limit exceeds 8,000 tokens/min,
# so plans use low reasoning effort (≈3k-token replies, measured) under a 4,500-token cap.
PREP_PLAN_MAX_TOKENS = env.int("PREP_PLAN_MAX_TOKENS", default=4500)
PREP_LLM_EFFORT = env("PREP_LLM_EFFORT", default="low")
# Web research into the company's past interview experiences before planning
# (Groq's built-in browser_search; one search costs ≈4–6k input tokens).
PREP_RESEARCH = env.bool("PREP_RESEARCH", default=True)
PREP_RESEARCH_MAX_TOKENS = env.int("PREP_RESEARCH_MAX_TOKENS", default=1500)
# A lesson (notes + 5-question quiz) for a plan item KAFKA's question bank doesn't cover.
PREP_LESSON_MAX_TOKENS = env.int("PREP_LESSON_MAX_TOKENS", default=3500)

# ---------------------------------------------------------------------------
# Practice answers on concept questions (apps/assistant/answers.py)
# ---------------------------------------------------------------------------
ANSWER_MIN_CHARS = env.int("ANSWER_MIN_CHARS", default=20)
ANSWER_MAX_CHARS = env.int("ANSWER_MAX_CHARS", default=4000)
ANSWER_REVIEW_MAX_TOKENS = env.int("ANSWER_REVIEW_MAX_TOKENS", default=1500)  # one review ≈1–2k tokens in all
ANSWER_REVIEW_EFFORT = env("ANSWER_REVIEW_EFFORT", default="low")
# Speech-to-text for voice answers (Groq Whisper; has its own audio limits, separate from chat tokens).
TRANSCRIBE_MODEL = env("TRANSCRIBE_MODEL", default="whisper-large-v3")
INTERVIEW_ANSWER_MAX_CHARS = env.int("INTERVIEW_ANSWER_MAX_CHARS", default=4000)
INTERVIEW_FOLLOWUP_MAX_TOKENS = env.int("INTERVIEW_FOLLOWUP_MAX_TOKENS", default=900)
INTERVIEW_HR_MAX_TOKENS = env.int("INTERVIEW_HR_MAX_TOKENS", default=900)
INTERVIEW_REPORT_MAX_TOKENS = env.int("INTERVIEW_REPORT_MAX_TOKENS", default=3500)
# The interviewer's voice: Groq Orpheus text-to-speech. Generated audio is cached on disk by
# (model, voice, text), so a question bank question is synthesised once for everyone; only the AI's
# follow-ups cost new requests. Free tier at the time of writing: 100 requests/day, ~1,200 chars/min.
# AI review of an accepted solution, and rating of the student's explanation (≈2–3k tokens each).
CODE_REVIEW_MAX_TOKENS = env.int("CODE_REVIEW_MAX_TOKENS", default=1800)
# Practise with AI: a question written for the student (coding problems are the longest, ≈2–4k tokens).
PRACTICE_MAX_TOKENS = env.int("PRACTICE_MAX_TOKENS", default=4000)
PRACTICE_EFFORT = env("PRACTICE_EFFORT", default="medium")  # the answer key must be right: think a little
TTS_MODEL = env("TTS_MODEL", default="canopylabs/orpheus-v1-english")
TTS_VOICES = env.list("TTS_VOICES", default=["diana", "hannah", "autumn"])  # female voices first
TTS_MAX_CHARS = env.int("TTS_MAX_CHARS", default=600)
TTS_CACHE_DIR = Path(env("TTS_CACHE_DIR", default=str(BASE_DIR / "media" / "tts")))
TRANSCRIBE_MAX_BYTES = env.int("TRANSCRIBE_MAX_BYTES", default=8 * 1024 * 1024)  # ≈ several minutes of compressed audio

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "[{levelname}] {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
