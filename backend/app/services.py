"""Shared domain services: coin awards, streaks, stage unlocks, activity touch.

All coin movements go through award()/spend() which are append-only and
idempotent — the browser can never create or alter a balance directly.
"""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from .config import settings
from .models import CoinLedger, Lesson, LessonProgress, SpeakingSession, User


def coin_balance(db: Session, user_id: int) -> int:
    total = db.query(func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
        CoinLedger.user_id == user_id
    ).scalar()
    return int(total)


def award(db: Session, user: User, amount: int, xp: int, reason: str, idempotency_key: str, meta: dict | None = None) -> bool:
    """Append a credit to the ledger. Returns False when the key already exists."""
    exists = db.query(CoinLedger.id).filter(CoinLedger.idempotency_key == idempotency_key).first()
    if exists:
        return False
    db.add(CoinLedger(
        user_id=user.id, amount=amount, xp=xp, reason=reason,
        idempotency_key=idempotency_key, meta=meta or {},
    ))
    user.xp = (user.xp or 0) + xp
    db.commit()
    return True


def spend(db: Session, user: User, amount: int, reason: str, idempotency_key: str, meta: dict | None = None) -> bool:
    """Append a debit. Server checks balance — never trust the client."""
    if amount <= 0:
        return False
    if coin_balance(db, user.id) < amount:
        return False
    exists = db.query(CoinLedger.id).filter(CoinLedger.idempotency_key == idempotency_key).first()
    if exists:
        return False
    db.add(CoinLedger(
        user_id=user.id, amount=-amount, xp=0, reason=reason,
        idempotency_key=idempotency_key, meta=meta or {},
    ))
    db.commit()
    return True


def touch_activity(db: Session, user: User) -> None:
    """Update streak from verified activity (not app-open time). Streak milestones pay coins once."""
    today = date.today().isoformat()
    if user.last_active_date == today:
        db.commit()
        return
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if user.last_active_date == yesterday:
        user.streak_days = (user.streak_days or 0) + 1
    else:
        user.streak_days = 1
    user.last_active_date = today
    db.commit()
    if user.streak_days and user.streak_days % 7 == 0:
        award(db, user, settings.COIN_STREAK_MILESTONE, 10,
              f"streak_milestone_{user.streak_days}",
              f"streak:{user.id}:{user.streak_days}")


def advance_stages(db: Session, user: User) -> int:
    """Unlock progression by demonstrated mastery: >=60% of a stage's lessons completed."""
    reached = user.stage_id or 1
    while reached < 10:
        total = db.query(func.count(Lesson.id)).filter(Lesson.stage == reached).scalar() or 0
        if total == 0:
            break
        done = db.query(func.count(LessonProgress.id)).join(
            Lesson, Lesson.id == LessonProgress.lesson_id
        ).filter(LessonProgress.user_id == user.id, Lesson.stage == reached).scalar() or 0
        if done / total >= 0.6:
            reached += 1
        else:
            break
    if reached != user.stage_id:
        user.stage_id = reached
        db.commit()
    return reached


def speaking_reward_allowed_today(db: Session, user: User) -> tuple[bool, int]:
    """Daily cap + anti-idle guard for speaking rewards (configurable, default 3/day)."""
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    count = db.query(func.count(SpeakingSession.id)).filter(
        SpeakingSession.user_id == user.id, SpeakingSession.created_at >= start
    ).scalar() or 0
    return count < settings.DAILY_SPEAKING_REWARD_CAP, count


def today_evidence_count(db: Session, user: User) -> int:
    """Verified learning evidence accumulated today (lessons, quizzes, speaking)."""
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    lessons = db.query(func.count(LessonProgress.id)).filter(
        LessonProgress.user_id == user.id, LessonProgress.completed_at >= start
    ).scalar() or 0
    speaking = db.query(func.count(SpeakingSession.id)).filter(
        SpeakingSession.user_id == user.id, SpeakingSession.created_at >= start
    ).scalar() or 0
    return lessons + speaking
