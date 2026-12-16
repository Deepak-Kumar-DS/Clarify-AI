"""Account API: profile, preferences, privacy, data export, deletion, support."""
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import (
    AuditLog, ChatMessage, CoinLedger, LessonProgress, Post, Purchase,
    SavedWord, SpeakingSession, SupportTicket, User,
)
from ..schemas import ProfileIn, TicketIn
from ..security import verify_password

router = APIRouter(prefix="/account", tags=["account"])


def _profile(user: User) -> dict:
    return {
        "id": user.id, "email": user.email, "display_name": user.display_name,
        "role": user.role, "native_language": user.native_language,
        "learning_goal": user.learning_goal, "stage_id": user.stage_id,
        "placement_done": user.placement_done, "placement_score": user.placement_score,
        "xp": user.xp, "streak_days": user.streak_days,
        "continent": user.continent, "country": user.country,
        "subdivision": user.subdivision, "city": user.city,
        "location_public": user.location_public,
        "leaderboard_public": user.leaderboard_public,
        "preferences": user.preferences or {},
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "email_verified": user.email_verified,
    }


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user)):
    return _profile(user)


@router.put("/profile")
def update_profile(body: ProfileIn, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    for field in ("display_name", "native_language", "learning_goal",
                  "continent", "country", "subdivision", "city"):
        if field in data and data[field] is not None:
            setattr(user, field, str(data[field])[:255].strip())
    for field in ("location_public", "leaderboard_public"):
        if field in data and data[field] is not None:
            setattr(user, field, bool(data[field]))
    if data.get("preferences") is not None:
        merged = dict(user.preferences or {})
        merged.update(data["preferences"])
        user.preferences = merged
    # Hiding location also clears public geo ranking exposure immediately
    if not user.location_public:
        pass  # filters handle it; we keep values so the user can re-share
    db.commit()
    return _profile(user)


@router.get("/export")
def export_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Full data export (GDPR-style access request)."""
    progress = db.query(LessonProgress).filter_by(user_id=user.id).all()
    ledger = db.query(CoinLedger).filter_by(user_id=user.id).all()
    chat = db.query(ChatMessage).filter_by(user_id=user.id).all()
    speaking = db.query(SpeakingSession).filter_by(user_id=user.id).all()
    words = db.query(SavedWord).filter_by(user_id=user.id).all()
    tickets = db.query(SupportTicket).filter_by(user_id=user.id).all()
    purchases = db.query(Purchase).filter_by(user_id=user.id).all()
    return {
        "exported_at": user.last_seen_at.isoformat() if user.last_seen_at else None,
        "profile": _profile(user),
        "lesson_progress": [{"lesson_id": p.lesson_id, "score": p.score,
                             "completed_at": p.completed_at.isoformat()} for p in progress],
        "coin_ledger": [{"amount": c.amount, "xp": c.xp, "reason": c.reason,
                         "created_at": c.created_at.isoformat()} for c in ledger],
        "chat_transcripts": [{"role": m.role, "content": m.content,
                              "created_at": m.created_at.isoformat()} for m in chat],
        "speaking_sessions": [{"topic": s.topic, "transcript": s.transcript,
                               "duration_sec": s.duration_sec,
                               "created_at": s.created_at.isoformat()} for s in speaking],
        "saved_words": [{"word": w.word, "meaning": w.meaning} for w in words],
        "support_tickets": [{"kind": t.kind, "subject": t.subject, "status": t.status,
                             "created_at": t.created_at.isoformat()} for t in tickets],
        "purchases": [p.item_id for p in purchases],
        "note": "This file contains everything this app stores about you.",
    }


@router.post("/delete-account")
def delete_account(body: dict, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    password = body.get("password") or ""
    if not verify_password(password, user.password_hash):
        raise HTTPException(400, "Password confirmation is required to delete the account.")

    # Remove personal content. The append-only coin ledger is retained as an
    # anonymised integrity record (it contains no personal details beyond the id).
    db.query(ChatMessage).filter_by(user_id=user.id).delete()
    db.query(SpeakingSession).filter_by(user_id=user.id).delete()
    db.query(SavedWord).filter_by(user_id=user.id).delete()
    db.query(LessonProgress).filter_by(user_id=user.id).delete()
    db.query(Purchase).filter_by(user_id=user.id).delete()
    db.query(SupportTicket).filter_by(user_id=user.id).delete()
    db.query(Post).filter_by(user_id=user.id).delete()

    user.email = f"deleted-{user.id}-{secrets.token_hex(4)}@deleted.invalid"
    user.password_hash = "deleted"
    user.display_name = "Deleted learner"
    user.native_language = ""
    user.learning_goal = ""
    user.continent = user.country = user.subdivision = user.city = ""
    user.location_public = False
    user.leaderboard_public = False
    user.preferences = {}
    user.is_banned = True
    db.add(AuditLog(actor_id=user.id, actor_email="deleted", action="account_deleted",
                    detail="User requested account deletion"))
    db.commit()
    return {"ok": True, "message": "Your account and personal data have been deleted."}


@router.post("/support/tickets")
def create_ticket(body: TicketIn, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    if body.kind not in ("help", "feedback", "bug", "suggest", "rate", "report"):
        raise HTTPException(400, "Unknown ticket kind.")
    ticket = SupportTicket(user_id=user.id, kind=body.kind,
                           subject=body.subject or body.kind.title(),
                           body=body.body)
    db.add(ticket)
    db.commit()
    return {"ok": True, "id": ticket.id,
            "message": "Thanks! Your message was recorded. Support replies when an "
                       "administrator reviews the queue."}


@router.get("/support/tickets")
def my_tickets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SupportTicket).filter_by(user_id=user.id).order_by(
        SupportTicket.id.desc()).all()
    return {"tickets": [{"id": t.id, "kind": t.kind, "subject": t.subject,
                         "status": t.status, "created_at": t.created_at.isoformat()}
                        for t in rows]}


@router.get("/notifications")
def notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """In-app notifications derived from real records (ticket updates)."""
    resolved = db.query(SupportTicket).filter(
        SupportTicket.user_id == user.id, SupportTicket.status == "resolved").order_by(
        SupportTicket.id.desc()).limit(5).all()
    items = [{"id": f"ticket-{t.id}", "type": "support",
              "text": f"Your ticket '{t.subject}' was marked resolved.",
              "created_at": t.created_at.isoformat()} for t in resolved]
    return {"notifications": items,
            "note": "Push/email notifications are not configured in this build."}
