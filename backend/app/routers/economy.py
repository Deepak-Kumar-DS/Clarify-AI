"""Panda Coins API: balance, append-only ledger, missions, coin shop.

Coins are non-cash, non-withdrawable reward points. Every movement is
server-authoritative with an idempotency key — the browser never sets balances.
"""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import CoinLedger, Purchase, ShopItem, User
from ..schemas import ClaimIn, ShopBuyIn
from ..services import award, coin_balance, spend, today_evidence_count, touch_activity

router = APIRouter(prefix="/economy", tags=["economy"])

REWARD_RULES = [
    {"id": "lesson_complete", "action": "Complete a lesson (quiz passed)", "coins": "COIN_LESSON_COMPLETE"},
    {"id": "quiz_pass", "action": "Pass a quiz (70%+)", "coins": "COIN_QUIZ_PASS"},
    {"id": "quiz_perfect", "action": "Score 100% on a quiz", "coins": "COIN_QUIZ_PERFECT"},
    {"id": "speaking_practice", "action": "Finish a speaking session (daily cap applies)", "coins": "COIN_SPEAKING"},
    {"id": "daily_goal", "action": "Claim daily goal (1 verified activity/day)", "coins": "COIN_DAILY_GOAL"},
    {"id": "streak_milestone", "action": "Every 7-day streak milestone", "coins": "COIN_STREAK_MILESTONE"},
]


@router.get("/")
def wallet(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    earned = db.query(func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
        CoinLedger.user_id == user.id, CoinLedger.amount > 0).scalar() or 0
    spent = db.query(func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
        CoinLedger.user_id == user.id, CoinLedger.amount < 0).scalar() or 0
    rules = []
    for r in REWARD_RULES:
        rules.append({**r, "coins": getattr(settings, r["coins"])})
    return {"balance": coin_balance(db, user.id), "earned_total": int(earned),
            "spent_total": int(abs(spent)), "rules": rules,
            "disclaimer": ("Panda Coins are non-cash in-app reward points. They are not "
                           "money, not withdrawable, not transferable, and not an "
                           "investment. Balances come from the server ledger.")}


@router.get("/ledger")
def ledger(limit: int = 50, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    rows = db.query(CoinLedger).filter_by(user_id=user.id).order_by(
        CoinLedger.id.desc()).limit(min(limit, 200)).all()
    return {"transactions": [{"id": r.id, "amount": r.amount, "xp": r.xp,
                              "reason": r.reason, "meta": r.meta,
                              "created_at": r.created_at.isoformat()} for r in rows],
            "balance": coin_balance(db, user.id)}


@router.get("/missions")
def missions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    evidence = today_evidence_count(db, user)
    today = datetime.now(timezone.utc).date().isoformat()
    claimed = db.query(CoinLedger.id).filter_by(
        idempotency_key=f"daily:{user.id}:{today}").first()
    return {
        "daily_goal": {"target": 1, "progress": min(evidence, 1),
                       "claimed": bool(claimed),
                       "reward": settings.COIN_DAILY_GOAL,
                       "hint": "Complete one lesson or speaking session, then claim."},
        "streak": {"days": user.streak_days, "next_milestone": 7 - ((user.streak_days or 0) % 7),
                   "reward": settings.COIN_STREAK_MILESTONE},
    }


@router.post("/claim")
def claim(body: ClaimIn, user: User = Depends(get_current_user),
          db: Session = Depends(get_db)):
    if body.kind != "daily_goal":
        raise HTTPException(400, "Unknown reward kind.")
    evidence = today_evidence_count(db, user)
    if evidence < 1:
        raise HTTPException(400, "Complete one lesson or speaking session first — "
                                 "rewards require verified learning activity.")
    today = datetime.now(timezone.utc).date().isoformat()
    awarded = award(db, user, settings.COIN_DAILY_GOAL, 15, "daily_goal",
                    f"daily:{user.id}:{today}")
    if not awarded:
        raise HTTPException(409, "Daily goal already claimed today.")
    touch_activity(db, user)
    return {"ok": True, "coins": coin_balance(db, user.id),
            "claimed": settings.COIN_DAILY_GOAL}


@router.get("/shop")
def shop(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(ShopItem).filter_by(active=True).all()
    owned = {p.item_id for p in db.query(Purchase).filter_by(user_id=user.id).all()}
    return {"items": [{"id": i.id, "name": i.name, "kind": i.kind, "cost": i.cost,
                       "payload": i.payload, "owned": i.id in owned} for i in items],
            "balance": coin_balance(db, user.id)}


@router.post("/shop/buy")
def buy(body: ShopBuyIn, user: User = Depends(get_current_user),
        db: Session = Depends(get_db)):
    item = db.get(ShopItem, body.item_id)
    if not item or not item.active:
        raise HTTPException(404, "Item not found.")
    if db.query(Purchase.id).filter_by(user_id=user.id, item_id=item.id).first():
        raise HTTPException(409, "You already own this item.")
    ok = spend(db, user, item.cost, f"shop:{item.id}", f"buy:{user.id}:{item.id}")
    if not ok:
        raise HTTPException(400, "Not enough Panda Coins — keep learning to earn more!")
    db.add(Purchase(user_id=user.id, item_id=item.id))
    db.commit()
    return {"ok": True, "item": item.id, "coins": coin_balance(db, user.id),
            "payload": item.payload}
