"""Panda AI tutor API: chat, roleplay, transcripts, memory controls.

Voice (STT/TTS) runs in the browser via the Web Speech API — no cloud speech
keys are embedded in the frontend. This endpoint handles text conversation.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import ChatMessage, User
from ..schemas import ChatIn
from ..security import rate_limit
from ..tutor import tutor_reply

router = APIRouter(prefix="/panda", tags=["panda"])

SCENARIOS = {
    "restaurant": "Restaurant — order food politely",
    "airport": "Airport — check in for a flight",
    "railway": "Railway station — buy a ticket",
    "hotel": "Hotel — book a room",
    "shopping": "Shop — ask about price and size",
    "hospital": "Hospital — describe a problem",
    "bank": "Bank — open an account",
    "directions": "City directions — ask and understand",
    "interview": "Job interview — introduce yourself",
    "presentation": "Office — give a short presentation",
    "doctor": "Doctor appointment — describe symptoms",
    "phone": "Telephone call — handle a call",
}


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _history(db: Session, user_id: int, limit: int = 30) -> list[ChatMessage]:
    rows = db.query(ChatMessage).filter_by(user_id=user_id).order_by(
        ChatMessage.id.desc()).limit(limit).all()
    return list(reversed(rows))


@router.get("/status")
def status(user: User = Depends(get_current_user)):
    """Honest capability report for the UI."""
    return {
        "llm_configured": bool(settings.LLM_API_KEY),
        "engine": "ai" if settings.LLM_API_KEY else "tutor",
        "model": settings.LLM_MODEL if settings.LLM_API_KEY else None,
        "voice": {
            "stt": "browser",
            "tts": "browser",
            "note": ("Speech recognition and synthesis run through your browser's "
                     "built-in Web Speech API (Chrome/Edge recommended). No cloud "
                     "speech provider is configured, and the microphone is only "
                     "used when you press the mic button."),
        },
        "fallback_note": None if settings.LLM_API_KEY else
        ("The built-in rule-based tutor engine is active. Set LLM_API_KEY in .env "
         "to connect a large language model — see README.md."),
    }


@router.get("/history")
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = _history(db, user.id, 200)
    return {"messages": [{"id": r.id, "role": r.role, "content": r.content,
                          "mode": r.mode, "scenario": r.scenario,
                          "source": r.source, "created_at": r.created_at.isoformat()}
                         for r in rows]}


@router.delete("/history")
def clear_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(ChatMessage).filter_by(user_id=user.id).delete()
    db.commit()
    return {"ok": True, "message": "Conversation memory cleared from this account."}


async def _respond(db: Session, user: User, message: str, mode: str, scenario: str) -> dict:
    rows = _history(db, user.id, 24)
    history = [{"role": r.role, "content": r.content} for r in rows]

    result = None
    if settings.LLM_API_KEY:
        from ..tutor import llm_reply
        result = await llm_reply(message, mode, user.display_name, history, scenario)
    if result is None:
        result = tutor_reply(message, mode, user.display_name, history, scenario)

    db.add(ChatMessage(user_id=user.id, role="user", content=message[:4000],
                       mode=mode, scenario=scenario))
    db.add(ChatMessage(user_id=user.id, role="assistant", content=result["reply"],
                       mode=mode, scenario=scenario, source=result["source"]))
    db.commit()
    return result


@router.post("/chat")
async def chat(body: ChatIn, request: Request, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    if not rate_limit(f"chat:{user.id}", settings.CHAT_RATE_LIMIT):
        raise HTTPException(429, "Panda is catching his breath — try again in a minute.")
    message = body.message.strip()
    if not message:
        raise HTTPException(400, "Message cannot be empty.")
    if body.mode not in ("beginner", "intermediate", "advanced"):
        raise HTTPException(400, "Unknown mode.")
    result = await _respond(db, user, message, body.mode, body.scenario)
    return {"reply": result["reply"], "source": result["source"],
            "corrections": result["corrections"], "hint_hi": result["hint_hi"],
            "note": result["note"]}


@router.post("/roleplay/start")
async def roleplay_start(body: dict, user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    scenario = (body.get("scenario") or "").strip()
    if scenario not in SCENARIOS:
        raise HTTPException(400, "Unknown scenario.")
    # Seed the scene with an in-role opener from the tutor engine.
    opener = tutor_reply("start", "intermediate", user.display_name, [], scenario)
    db.add(ChatMessage(user_id=user.id, role="assistant", content=opener["reply"],
                       mode="intermediate", scenario=scenario, source="tutor"))
    db.commit()
    return {"scenario": scenario, "label": SCENARIOS[scenario],
            "reply": opener["reply"], "source": opener["source"]}


@router.get("/scenarios")
def scenarios():
    return {"scenarios": [{"id": k, "label": v} for k, v in SCENARIOS.items()]}
