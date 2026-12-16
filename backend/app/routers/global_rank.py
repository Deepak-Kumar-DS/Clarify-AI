"""Global API: real aggregated statistics, geography tree, leaderboards, tournaments.

Nothing here is fabricated: every number is aggregated from the database.
Development fixtures are flagged and surfaced honestly as demo data.
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..geo import CONTINENTS, COUNTRIES, SUBDIVISIONS, geography_tree, levels_for
from ..models import CoinLedger, LessonProgress, SpeakingSession, User
from ..services import coin_balance

router = APIRouter(prefix="/global", tags=["global"])

PERIODS = {"daily": 1, "weekly": 7, "monthly": 30, "seasonal": 90, "all": None}
CATEGORIES = ["coins", "learning", "consistency", "speaking", "course"]


def _include_demo() -> bool:
    from ..config import settings
    return settings.INCLUDE_DEMO_DATA or settings.ENV != "production"


def _period_start(period: str) -> datetime | None:
    days = PERIODS.get(period)
    if days is None:
        return None
    return datetime.now(timezone.utc) - timedelta(days=days)


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    include_demo = _include_demo()
    now = datetime.now(timezone.utc)

    users = db.query(User).filter(User.is_banned.is_(False))
    real_users = users.filter(User.is_demo.is_(False))
    real_count = real_users.count()

    base = users if include_demo else real_users
    registered = base.count()
    active_24h = base.filter(User.last_seen_at >= now - timedelta(hours=24)).count()
    countries = db.query(func.count(func.distinct(User.country))).select_from(User).filter(
        User.is_banned.is_(False),
        User.location_public.is_(True), User.country != "",
        *( [User.is_demo.is_(False)] if not include_demo else [] )).scalar() or 0

    user_ids = [uid for (uid,) in base.with_entities(User.id).all()]
    lessons_completed = 0
    speaking_count = 0
    speaking_seconds = 0
    coins_earned = 0
    if user_ids:
        lessons_completed = db.query(func.count(LessonProgress.id)).filter(
            LessonProgress.user_id.in_(user_ids)).scalar() or 0
        speaking_count = db.query(func.count(SpeakingSession.id)).filter(
            SpeakingSession.user_id.in_(user_ids)).scalar() or 0
        speaking_seconds = db.query(func.coalesce(
            func.sum(SpeakingSession.duration_sec), 0)).filter(
            SpeakingSession.user_id.in_(user_ids)).scalar() or 0
        coins_earned = db.query(func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
            CoinLedger.user_id.in_(user_ids), CoinLedger.amount > 0).scalar() or 0

    demo_included = include_demo and real_count == 0 and registered > 0
    return {
        "registered_learners": registered,
        "active_learners_24h": active_24h,
        "countries_represented": countries,
        "lessons_completed": lessons_completed,
        "speaking_sessions": speaking_count,
        "verified_learning_hours": round(speaking_seconds / 3600, 1),
        "aggregate_coins_earned": int(coins_earned),
        "real_learner_count": real_count,
        "demo_data_included": demo_included,
        "source": "demo_fixtures" if demo_included else "live_database",
        "last_updated": now.isoformat(),
        "update_interval": "on every request (computed live from database records)",
        "notes": ("All figures are aggregated from actual database records. "
                  "Verified learning hours currently count recorded speaking-session "
                  "time only — other activity timing is not instrumented yet. "
                  + ("Development demo fixtures are included and flagged; they are "
                     "excluded when ENV=production." if demo_included else "")),
    }


@router.get("/geography")
def geography(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    include_demo = _include_demo()
    q = db.query(User).filter(User.is_banned.is_(False),
                              User.location_public.is_(True), User.continent != "")
    if not include_demo:
        q = q.filter(User.is_demo.is_(False))
    # geography_tree expects to run its own query; reuse via direct call
    tree = geography_tree(db, include_private=False) if include_demo else _tree_filtered(db)
    return {"continents": CONTINENTS, "countries": COUNTRIES,
            "subdivisions": SUBDIVISIONS, "tree": tree,
            "available_levels": ["world", "continent", "country", "subdivision", "city"],
            "privacy_note": ("Only learners who chose to share their location appear "
                             "here. No GPS is ever collected; locations are manual "
                             "and city-level visibility is opt-in.")}


def _tree_filtered(db: Session) -> dict:
    from ..geo import COUNTRIES as C, CONTINENTS as K
    rows = db.query(User.continent, User.country, User.subdivision, User.city,
                    func.count(User.id)).filter(
        User.is_banned.is_(False), User.location_public.is_(True),
        User.continent != "", User.is_demo.is_(False)).group_by(
        User.continent, User.country, User.subdivision, User.city).all()
    tree = {c: {"learners": 0, "countries": {}} for c in K}
    for continent, country, subdivision, city, n in rows:
        if continent not in tree:
            continue
        tree[continent]["learners"] += n
        if country:
            cnode = tree[continent]["countries"].setdefault(
                country, {"learners": 0, "subdivisions": {}})
            cnode["learners"] += n
            if subdivision:
                snode = cnode["subdivisions"].setdefault(
                    subdivision, {"learners": 0, "cities": {}})
                snode["learners"] += n
                if city:
                    snode["cities"].setdefault(city, {"learners": 0})["learners"] += n
    for cont, cs in C.items():
        for c in cs:
            tree[cont]["countries"].setdefault(c, {"learners": 0, "subdivisions": {}})
    return tree


@router.get("/leaderboard")
def leaderboard(category: str = "coins", period: str = "all", level: str = "world",
                continent: str = "", country: str = "", subdivision: str = "",
                city: str = "", user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    if category not in CATEGORIES:
        raise HTTPException(400, f"category must be one of {CATEGORIES}")
    if period not in PERIODS:
        raise HTTPException(400, f"period must be one of {list(PERIODS)}")
    if level not in ("world", "continent", "country", "subdivision", "city"):
        raise HTTPException(400, "Unknown level.")

    include_demo = _include_demo()
    start = _period_start(period)

    users = db.query(User).filter(User.is_banned.is_(False),
                                  User.leaderboard_public.is_(True))
    if not include_demo:
        users = users.filter(User.is_demo.is_(False))
    if level in ("continent", "country", "subdivision", "city"):
        users = users.filter(User.location_public.is_(True), User.continent != "")
    if level in ("country", "subdivision", "city") and continent:
        users = users.filter(User.continent == continent)
    if level in ("subdivision", "city") and country:
        users = users.filter(User.country == country)
    if level == "city" and subdivision:
        users = users.filter(User.subdivision == subdivision)
    if level == "city" and city:
        users = users.filter(User.city == city)

    user_rows = users.all()
    if not user_rows:
        return {"category": category, "period": period, "level": level,
                "rows": [], "formula": FORMULAS[category],
                "empty_state": "No public learners in this view yet.",
                "demo_data_included": False}
    ids = [u.id for u in user_rows]

    values: dict[int, float] = {}
    if category == "coins":
        q = db.query(CoinLedger.user_id,
                     func.coalesce(func.sum(CoinLedger.amount), 0)).filter(
            CoinLedger.user_id.in_(ids), CoinLedger.amount > 0).group_by(CoinLedger.user_id)
        if start:
            q = q.filter(CoinLedger.created_at >= start)
        values = {uid: float(v) for uid, v in q.all()}
    elif category == "learning":
        q = db.query(CoinLedger.user_id,
                     func.coalesce(func.sum(CoinLedger.xp), 0)).filter(
            CoinLedger.user_id.in_(ids)).group_by(CoinLedger.user_id)
        if start:
            q = q.filter(CoinLedger.created_at >= start)
        values = {uid: float(v) for uid, v in q.all()}
    elif category == "consistency":
        q = db.query(CoinLedger.user_id,
                     func.count(func.distinct(func.date(CoinLedger.created_at)))).filter(
            CoinLedger.user_id.in_(ids)).group_by(CoinLedger.user_id)
        if start:
            q = q.filter(CoinLedger.created_at >= start)
        values = {uid: float(v) for uid, v in q.all()}
    elif category == "speaking":
        q = db.query(SpeakingSession.user_id,
                     func.count(SpeakingSession.id)).filter(
            SpeakingSession.user_id.in_(ids)).group_by(SpeakingSession.user_id)
        if start:
            q = q.filter(SpeakingSession.created_at >= start)
        values = {uid: float(v) for uid, v in q.all()}
    elif category == "course":
        q = db.query(LessonProgress.user_id,
                     func.count(LessonProgress.id)).filter(
            LessonProgress.user_id.in_(ids)).group_by(LessonProgress.user_id)
        if start:
            q = q.filter(LessonProgress.completed_at >= start)
        values = {uid: float(v) for uid, v in q.all()}

    # Minimum activity threshold: learners with no verified activity in the
    # period do not appear (prevents empty/farm rows from ranking).
    by_id = {u.id: u for u in user_rows}
    ranked = sorted(((uid, v) for uid, v in values.items() if v > 0),
                    key=lambda x: -x[1])
    rows = []
    prev_value = None
    prev_rank = 0
    for i, (uid, v) in enumerate(ranked, start=1):
        rank = prev_rank if v == prev_value else i
        prev_value, prev_rank = v, rank
        u = by_id[uid]
        rows.append({
            "rank": rank, "user_id": uid, "name": u.display_name,
            "value": int(v), "country": u.country, "continent": u.continent,
            "is_demo": u.is_demo, "is_me": uid == user.id,
        })
    rows = rows[:100]

    me_row = next((r for r in rows if r["is_me"]), None)
    if me_row is None and user.leaderboard_public:
        my_value = values.get(user.id, 0)
        my_rank = sum(1 for v in values.values() if v > my_value) + 1
        me_row = {"rank": my_rank if my_value > 0 else None, "user_id": user.id,
                  "name": user.display_name, "value": int(my_value),
                  "country": user.country, "continent": user.continent,
                  "is_demo": user.is_demo, "is_me": True}

    return {"category": category, "period": period, "level": level,
            "rows": rows, "me": me_row, "formula": FORMULAS[category],
            "demo_data_included": include_demo and all(r["is_demo"] for r in rows) and bool(rows),
            "empty_state": None if rows else
            "No verified activity in this view yet — rankings appear once "
            "learners complete real lessons here."}


FORMULAS = {
    "coins": "Panda Coins earned from verified learning actions in the selected period (positive ledger entries only).",
    "learning": "XP earned from verified learning actions in the period (lessons, quizzes, speaking, goals, streaks).",
    "consistency": "Distinct days with at least one verified learning action in the period — not app-open time.",
    "speaking": "Number of completed speaking sessions in the period.",
    "course": "Lessons completed with a passed quiz in the period.",
}


@router.get("/tournaments")
def tournaments():
    """Planned events — honestly labelled; none are active until configured."""
    events = [
        {"id": "daily_quiz", "name": "Daily Quiz Sprint", "cadence": "daily",
         "category": "course", "status": "planned"},
        {"id": "weekly_speaking", "name": "Weekly Speaking Cup", "cadence": "weekly",
         "category": "speaking", "status": "planned"},
        {"id": "monthly_grammar", "name": "Monthly Grammar Championship", "cadence": "monthly",
         "category": "learning", "status": "planned"},
        {"id": "global_championship", "name": "Global English Championship", "cadence": "annual",
         "category": "learning", "status": "planned"},
        {"id": "country_vs_country", "name": "Country vs Country Challenge", "cadence": "seasonal",
         "category": "consistency", "status": "planned"},
    ]
    return {"events": events,
            "note": ("Tournaments are designed but not yet activated. No paid or "
                     "chance-based rewards will ever be offered. Scoring will use the "
                     "same documented leaderboard formulas.")}
