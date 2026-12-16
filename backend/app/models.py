"""SQLAlchemy models — core data entities for Clarify AI."""
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    display_name = Column(String(80), nullable=False)
    role = Column(String(20), default="learner")  # learner | admin
    is_banned = Column(Boolean, default=False)
    is_demo = Column(Boolean, default=False)
    email_verified = Column(Boolean, default=True)

    native_language = Column(String(40), default="Hindi")
    learning_goal = Column(String(255), default="")
    stage_id = Column(Integer, default=1)          # highest stage reached
    placement_done = Column(Boolean, default=False)
    placement_score = Column(Integer, default=0)

    xp = Column(Integer, default=0)
    streak_days = Column(Integer, default=0)
    last_active_date = Column(String(10), default="")

    # Manual, opt-in location (never precise GPS)
    continent = Column(String(40), default="")
    country = Column(String(60), default="")
    subdivision = Column(String(60), default="")
    city = Column(String(60), default="")
    location_public = Column(Boolean, default=False)
    leaderboard_public = Column(Boolean, default=True)

    preferences = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow)
    last_seen_at = Column(DateTime, default=utcnow)


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True)
    stage = Column(Integer, nullable=False, index=True)
    chapter = Column(Integer, nullable=False, default=1)
    title = Column(String(200), nullable=False)
    objective = Column(String(400), default="")
    sort_order = Column(Integer, default=0)
    sections = Column(JSON, default=list)  # content blocks
    quiz = Column(JSON, default=list)      # [{q, options, answer, explain}]


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_progress_user_lesson"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), index=True)
    score = Column(Integer, default=0)  # best quiz score %
    completed_at = Column(DateTime, default=utcnow)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), index=True)
    score = Column(Integer, default=0)
    total = Column(Integer, default=0)
    answers = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)


class CoinLedger(Base):
    """Append-only, server-authoritative coin + XP ledger. Balances are derived."""

    __tablename__ = "coin_ledger"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_ledger_idem"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    amount = Column(Integer, default=0)   # Panda Coins (may be negative for spends)
    xp = Column(Integer, default=0)
    reason = Column(String(120), nullable=False)
    idempotency_key = Column(String(200), nullable=False)
    meta = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow, index=True)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    role = Column(String(12), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    mode = Column(String(20), default="beginner")
    scenario = Column(String(80), default="")
    source = Column(String(20), default="tutor")  # tutor | ai
    created_at = Column(DateTime, default=utcnow)


class SpeakingSession(Base):
    __tablename__ = "speaking_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    topic = Column(String(160), default="")
    transcript = Column(Text, default="")
    word_count = Column(Integer, default=0)
    duration_sec = Column(Integer, default=0)
    feedback = Column(JSON, default=dict)  # honest estimates, never "perfect score"
    created_at = Column(DateTime, default=utcnow, index=True)


class SavedWord(Base):
    __tablename__ = "saved_words"
    __table_args__ = (UniqueConstraint("user_id", "word", name="uq_saved_word"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    word = Column(String(80), nullable=False)
    meaning = Column(String(300), default="")
    example = Column(String(300), default="")
    created_at = Column(DateTime, default=utcnow)


class ShopItem(Base):
    __tablename__ = "shop_items"

    id = Column(String(40), primary_key=True)
    name = Column(String(120), nullable=False)
    kind = Column(String(30), default="outfit")  # outfit | theme | badge
    cost = Column(Integer, default=50)
    payload = Column(JSON, default=dict)
    active = Column(Boolean, default=True)


class Purchase(Base):
    __tablename__ = "purchases"
    __table_args__ = (UniqueConstraint("user_id", "item_id", name="uq_purchase"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    item_id = Column(String(40), ForeignKey("shop_items.id"))
    created_at = Column(DateTime, default=utcnow)


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    kind = Column(String(30), default="help")  # help | feedback | bug | suggest | rate | report
    subject = Column(String(200), default="")
    body = Column(Text, default="")
    status = Column(String(20), default="open")  # open | resolved
    created_at = Column(DateTime, default=utcnow)


class Group(Base):
    __tablename__ = "learning_groups"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    description = Column(String(400), default="")
    is_public = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("learning_groups.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    body = Column(Text, nullable=False)
    report_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    actor_id = Column(Integer, default=0)
    actor_email = Column(String(255), default="")
    action = Column(String(80), nullable=False)
    detail = Column(String(500), default="")
    created_at = Column(DateTime, default=utcnow, index=True)


class UserPolicyAcceptance(Base):
    """Versioned record of a user's explicit legal-policy acceptance."""
    __tablename__ = "user_policy_acceptances"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    policy_version = Column(String(30), nullable=False)
    accepted_at = Column(DateTime, default=utcnow, nullable=False)
    ip_address = Column(String(64), default="")
    user_agent = Column(String(500), default="")
