"""Admin control centre: role-protected management with audit logs."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_admin_user
from ..models import (
    AuditLog, ChatMessage, CoinLedger, Lesson, LessonProgress, Post,
    SpeakingSession, SupportTicket, User,
)
from ..schemas import AdminAdjustIn, AdminTicketIn
from ..services import award, coin_balance, spend

router = APIRouter(prefix="/admin", tags=["admin"])


def _audit(db: Session, actor: User, action: str, detail: str = "") -> None:
    db.add(AuditLog(actor_id=actor.id, actor_email=actor.email,
                    action=action, detail=detail[:500]))
    db.commit()


@router.get("/overview")
def overview(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    users = db.query(func.count(User.id)).scalar() or 0
    real_users = db.query(func.count(User.id)).filter(User.is_demo.is_(False)).scalar() or 0
    new_7d = db.query(func.count(User.id)).filter(
        User.created_at >= now - timedelta(days=7)).scalar() or 0
    lessons_done = db.query(func.count(LessonProgress.id)).scalar() or 0
    coins_issued = db.query(func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
        CoinLedger.amount > 0).scalar() or 0
    open_tickets = db.query(func.count(SupportTicket.id)).filter(
        SupportTicket.status == "open").scalar() or 0
    chats = db.query(func.count(ChatMessage.id)).scalar() or 0
    speaking = db.query(func.count(SpeakingSession.id)).scalar() or 0
    banned = db.query(func.count(User.id)).filter(User.is_banned.is_(True)).scalar() or 0
    return {
        "users_total": users, "users_real": real_users, "users_banned": banned,
        "new_users_7d": new_7d, "lessons_completed": lessons_done,
        "coins_issued": int(coins_issued), "open_tickets": open_tickets,
        "chat_messages": chats, "speaking_sessions": speaking,
        "llm_configured": bool(settings.LLM_API_KEY),
        "env": settings.ENV,
        "audit_enabled": True,
    }


@router.get("/users")
def list_users(limit: int = 50, search: str = "", admin: User = Depends(get_admin_user),
               db: Session = Depends(get_db)):
    q = db.query(User).order_by(User.id.desc())
    if search:
        like = f"%{search}%"
        q = q.filter((User.email.like(like)) | (User.display_name.like(like)))
    rows = q.limit(min(limit, 200)).all()
    return {"users": [{
        "id": u.id, "email": u.email, "display_name": u.display_name,
        "role": u.role, "is_banned": u.is_banned, "is_demo": u.is_demo,
        "stage_id": u.stage_id, "xp": u.xp, "coins": coin_balance(db, u.id),
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u in rows]}


@router.post("/users/{user_id}/ban")
def set_ban(user_id: int, body: dict, admin: User = Depends(get_admin_user),
            db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found.")
    if target.id == admin.id:
        raise HTTPException(400, "You cannot ban your own account.")
    target.is_banned = bool(body.get("banned"))
    _audit(db, admin, "user_ban" if target.is_banned else "user_unban",
           f"user={target.email}")
    return {"ok": True, "banned": target.is_banned}


@router.post("/coins/adjust")
def adjust_coins(body: AdminAdjustIn, admin: User = Depends(get_admin_user),
                 db: Session = Depends(get_db)):
    target = db.get(User, body.user_id)
    if not target:
        raise HTTPException(404, "User not found.")
    if body.amount == 0:
        raise HTTPException(400, "Amount cannot be zero.")
    idem = f"admin:{admin.id}:{target.id}:{body.amount}:{body.reason[:40]}"
    if body.amount > 0:
        award(db, target, body.amount, 0, f"admin_adjust:{body.reason[:60]}", idem)
    else:
        ok = spend(db, target, -body.amount, f"admin_adjust:{body.reason[:60]}", idem)
        if not ok:
            raise HTTPException(400, "Adjustment would make the balance negative.")
    _audit(db, admin, "coin_adjust",
           f"target={target.email} amount={body.amount} reason={body.reason}")
    return {"ok": True, "balance": coin_balance(db, target.id)}


@router.get("/tickets")
def tickets(status: str = "", admin: User = Depends(get_admin_user),
            db: Session = Depends(get_db)):
    q = db.query(SupportTicket).order_by(SupportTicket.id.desc())
    if status:
        q = q.filter(SupportTicket.status == status)
    rows = q.limit(100).all()
    return {"tickets": [{"id": t.id, "user_id": t.user_id, "kind": t.kind,
                         "subject": t.subject, "body": t.body, "status": t.status,
                         "created_at": t.created_at.isoformat()} for t in rows]}


@router.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, body: AdminTicketIn,
                  admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    if body.status not in ("open", "resolved"):
        raise HTTPException(400, "status must be open or resolved.")
    t = db.get(SupportTicket, ticket_id)
    if not t:
        raise HTTPException(404, "Ticket not found.")
    t.status = body.status
    _audit(db, admin, "ticket_status", f"ticket={t.id} status={body.status}")
    return {"ok": True, "status": t.status}


@router.get("/content")
def content_overview(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    rows = db.query(Lesson.stage, func.count(Lesson.id)).group_by(Lesson.stage).all()
    return {"lessons_by_stage": [{"stage": s, "count": c} for s, c in rows],
            "total": sum(c for _, c in rows),
            "note": "Lesson editing UI is planned; content ships as seed data in this build."}


@router.get("/audit")
def audit_log(limit: int = 50, admin: User = Depends(get_admin_user),
              db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 200)).all()
    return {"entries": [{"id": a.id, "actor": a.actor_email, "action": a.action,
                         "detail": a.detail,
                         "created_at": a.created_at.isoformat()} for a in rows]}


@router.get("/community")
def community_moderation(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    rows = db.query(Post).order_by(Post.id.desc()).limit(100).all()
    return {"posts": [{"id": p.id, "group_id": p.group_id, "user_id": p.user_id,
                       "body": p.body, "report_count": p.report_count,
                       "created_at": p.created_at.isoformat()} for p in rows]}
