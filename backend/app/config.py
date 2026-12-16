"""Clarify AI configuration. All secrets come from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # repo root
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME = os.getenv("APP_NAME", "Clarify AI")
    ENV = os.getenv("ENV", "development")  # development | production
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'panda_ai.db'}")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me")
    CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",") if x.strip()]
    TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "72"))

    # Optional LLM provider (provider-agnostic, OpenAI-compatible chat completions).
    # When empty, the built-in rule-based Panda tutor runs instead (clearly labelled).
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "20"))

    # Email service is NOT configured by default. Verification codes are returned
    # in API responses only in development mode so the flow can be tested.
    REQUIRE_EMAIL_VERIFICATION = os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true"

    # Demo fixtures are excluded from "live" global statistics unless enabled.
    INCLUDE_DEMO_DATA = os.getenv("INCLUDE_DEMO_DATA", "false").lower() == "true"

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@panda.ai")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "panda-admin-change-me")

    # Rate limits (requests per window)
    AUTH_RATE_LIMIT = int(os.getenv("AUTH_RATE_LIMIT", "10"))
    CHAT_RATE_LIMIT = int(os.getenv("CHAT_RATE_LIMIT", "30"))
    RATE_WINDOW_SECONDS = int(os.getenv("RATE_WINDOW_SECONDS", "60"))

    # Reward rules (configurable; must be balanced before launch)
    COIN_LESSON_COMPLETE = int(os.getenv("COIN_LESSON_COMPLETE", "10"))
    COIN_QUIZ_PASS = int(os.getenv("COIN_QUIZ_PASS", "5"))
    COIN_QUIZ_PERFECT = int(os.getenv("COIN_QUIZ_PERFECT", "10"))
    COIN_SPEAKING = int(os.getenv("COIN_SPEAKING", "12"))
    COIN_DAILY_GOAL = int(os.getenv("COIN_DAILY_GOAL", "20"))
    COIN_STREAK_MILESTONE = int(os.getenv("COIN_STREAK_MILESTONE", "25"))
    XP_LESSON_BASE = int(os.getenv("XP_LESSON_BASE", "20"))
    DAILY_SPEAKING_REWARD_CAP = int(os.getenv("DAILY_SPEAKING_REWARD_CAP", "3"))


settings = Settings()
