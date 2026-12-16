"""Learning API: stages, lessons, quizzes, placement, progress, speaking, vocabulary."""
import random
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import Lesson, LessonProgress, QuizAttempt, SavedWord, SpeakingSession, User
from ..schemas import PlacementIn, QuizSubmitIn, SpeakIn
from ..seed import LESSONS, PLACEMENT_QUESTIONS, STAGES
from ..services import (
    advance_stages, award, coin_balance, speaking_reward_allowed_today,
    today_evidence_count, touch_activity,
)

router = APIRouter(prefix="/learning", tags=["learning"])

PASS_MARK = 70


def _stage_progress(db: Session, user_id: int) -> dict[int, dict]:
    rows = db.query(
        Lesson.stage,
        func.count(Lesson.id),
        func.count(LessonProgress.id),
    ).outerjoin(
        LessonProgress,
        (LessonProgress.lesson_id == Lesson.id) & (LessonProgress.user_id == user_id),
    ).group_by(Lesson.stage).all()
    return {stage: {"total": total, "done": done} for stage, total, done in rows}


def _unlocked_through(db: Session, user: User) -> int:
    """Highest unlocked stage: placement/reached stage, advanced by mastery (>=60%)."""
    return advance_stages(db, user)


@router.get("/stages")
def list_stages(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    progress = _stage_progress(db, user.id)
    unlocked = _unlocked_through(db, user)
    out = []
    for s in STAGES:
        p = progress.get(s["id"], {"total": 0, "done": 0})
        out.append({
            **s,
            "lessons_total": p["total"], "lessons_done": p["done"],
            "unlocked": s["id"] <= unlocked,
            "completion": round(100 * p["done"] / p["total"]) if p["total"] else 0,
        })
    return {"stages": out, "current_stage": user.stage_id}


@router.get("/lessons")
def list_lessons(stage: int | None = None, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    q = db.query(Lesson).order_by(Lesson.stage, Lesson.chapter, Lesson.sort_order)
    if stage:
        q = q.filter(Lesson.stage == stage)
    lessons = q.all()
    unlocked = _unlocked_through(db, user)
    done_rows = db.query(LessonProgress.lesson_id, LessonProgress.score).filter(
        LessonProgress.user_id == user.id).all()
    done = {lid: score for lid, score in done_rows}
    return {"lessons": [{
        "id": l.id, "stage": l.stage, "chapter": l.chapter, "title": l.title,
        "objective": l.objective, "unlocked": l.stage <= unlocked,
        "completed": l.id in done, "best_score": done.get(l.id),
    } for l in lessons]}


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found.")
    if lesson.stage > _unlocked_through(db, user):
        raise HTTPException(403, "Complete earlier stages to unlock this lesson.")
    progress = db.query(LessonProgress).filter_by(user_id=user.id, lesson_id=lesson.id).first()
    # Answers stay on the server until the quiz is submitted.
    quiz_public = [{"i": i, "q": q["q"], "options": q["options"]}
                   for i, q in enumerate(lesson.quiz)]
    return {
        "id": lesson.id, "stage": lesson.stage, "chapter": lesson.chapter,
        "title": lesson.title, "objective": lesson.objective,
        "sections": lesson.sections, "quiz": quiz_public,
        "completed": bool(progress), "best_score": progress.score if progress else None,
    }


@router.post("/lessons/{lesson_id}/quiz")
def submit_quiz(lesson_id: int, body: QuizSubmitIn, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found.")
    if lesson.stage > _unlocked_through(db, user):
        raise HTTPException(403, "Lesson is locked.")
    if len(body.answers) != len(lesson.quiz):
        raise HTTPException(400, "Please answer every question before submitting.")

    correct = sum(1 for i, a in enumerate(body.answers) if a == lesson.quiz[i]["answer"])
    total = len(lesson.quiz)
    score = round(100 * correct / total)

    attempt = QuizAttempt(user_id=user.id, lesson_id=lesson.id, score=score,
                          total=total, answers=body.answers)
    db.add(attempt)
    db.commit()

    awarded = {}
    if score >= PASS_MARK:
        awarded["quiz_pass"] = award(db, user, settings.COIN_QUIZ_PASS, 5,
                                     "quiz_pass", f"quiz-pass:{user.id}:{lesson.id}")
        if score == 100:
            awarded["quiz_perfect"] = award(db, user, settings.COIN_QUIZ_PERFECT, 10,
                                            "quiz_perfect", f"quiz-perfect:{user.id}:{lesson.id}")
    touch_activity(db, user)

    review = [{
        "q": q["q"], "your": body.answers[i], "correct": q["answer"],
        "ok": body.answers[i] == q["answer"], "explain": q["explain"],
    } for i, q in enumerate(lesson.quiz)]
    return {"correct": correct, "total": total, "score": score,
            "passed": score >= PASS_MARK, "pass_mark": PASS_MARK,
            "review": review, "awarded": awarded,
            "coins": coin_balance(db, user.id)}


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: int, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson not found.")
    progress = db.query(LessonProgress).filter_by(user_id=user.id, lesson_id=lesson.id).first()
    last_attempt = db.query(QuizAttempt).filter_by(
        user_id=user.id, lesson_id=lesson.id).order_by(QuizAttempt.id.desc()).first()

    best = progress.score if progress else 0
    if last_attempt:
        best = max(best, last_attempt.score)
    if not progress and best < PASS_MARK:
        raise HTTPException(400, f"Pass the quiz ({PASS_MARK}%+) to complete this lesson — "
                                 "progress is based on demonstrated mastery.")

    if not progress:
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, score=best))
        db.commit()
    else:
        if best > progress.score:
            progress.score = best
            db.commit()

    awarded = award(db, user, settings.COIN_LESSON_COMPLETE,
                    settings.XP_LESSON_BASE, "lesson_complete",
                    f"lesson:{user.id}:{lesson.id}")
    unlocked = advance_stages(db, user)
    touch_activity(db, user)
    return {"ok": True, "lesson_awarded": awarded, "score": best,
            "coins": coin_balance(db, user.id), "xp": user.xp,
            "stage_reached": unlocked,
            "stage_up": unlocked > (user.stage_id or 1)}


@router.get("/placement")
def get_placement(user: User = Depends(get_current_user)):
    return {"questions": [{"i": i, "q": q["q"], "options": q["options"]}
                          for i, q in enumerate(PLACEMENT_QUESTIONS)],
            "done": user.placement_done, "score": user.placement_score}


@router.post("/placement")
def submit_placement(body: PlacementIn, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    if len(body.answers) != len(PLACEMENT_QUESTIONS):
        raise HTTPException(400, "Please answer every placement question.")
    score = sum(1 for i, a in enumerate(body.answers)
                if a == PLACEMENT_QUESTIONS[i]["answer"])
    recommended = {0: 1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 9}.get(score, 1)
    user.placement_done = True
    user.placement_score = score
    if recommended > (user.stage_id or 1):
        user.stage_id = recommended
    db.commit()
    stage = next(s for s in STAGES if s["id"] == user.stage_id)
    return {"score": score, "total": len(PLACEMENT_QUESTIONS),
            "recommended_stage": recommended, "stage": stage,
            "message": f"You scored {score}/{len(PLACEMENT_QUESTIONS)}. "
                       f"Starting at: {stage['name']}."}


@router.get("/summary")
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from ..models import CoinLedger
    unlocked = _unlocked_through(db, user)
    progress = _stage_progress(db, user.id)

    # Next lesson to continue
    next_lesson = None
    for l in db.query(Lesson).order_by(Lesson.stage, Lesson.chapter, Lesson.sort_order):
        if l.stage > unlocked:
            break
        done = db.query(LessonProgress.id).filter_by(user_id=user.id, lesson_id=l.id).first()
        if not done:
            next_lesson = {"id": l.id, "title": l.title, "stage": l.stage}
            break

    lessons_today = db.query(func.count(LessonProgress.id)).filter(
        LessonProgress.user_id == user.id,
        LessonProgress.completed_at >= datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0)).scalar() or 0
    speaking_total = db.query(func.count(SpeakingSession.id)).filter_by(
        user_id=user.id).scalar() or 0
    lessons_total = sum(p["done"] for p in progress.values())
    perfect = db.query(QuizAttempt.id).filter(
        QuizAttempt.user_id == user.id, QuizAttempt.score == 100).first()
    balance = coin_balance(db, user.id)
    claimed = db.query(CoinLedger.id).filter_by(
        idempotency_key=f"daily:{user.id}:{datetime.now(timezone.utc).date().isoformat()}").first()

    achievements = [
        {"id": "first_step", "name": "First Steps", "desc": "Complete your first lesson",
         "earned": lessons_total >= 1},
        {"id": "quiz_master", "name": "Quiz Master", "desc": "Score 100% on any quiz",
         "earned": bool(perfect)},
        {"id": "speaker", "name": "Brave Speaker", "desc": "Finish a speaking session",
         "earned": speaking_total >= 1},
        {"id": "steady_five", "name": "Steady Five", "desc": "5-day learning streak",
         "earned": (user.streak_days or 0) >= 5},
        {"id": "week_warrior", "name": "Week Warrior", "desc": "7-day learning streak",
         "earned": (user.streak_days or 0) >= 7},
        {"id": "stage_up", "name": "Moving Up", "desc": "Reach stage 3 or higher",
         "earned": unlocked >= 3},
        {"id": "coin_collector", "name": "Coin Collector", "desc": "Hold 100+ Panda Coins",
         "earned": balance >= 100},
        {"id": "fluency_path", "name": "Halfway Hero", "desc": "Reach stage 6",
         "earned": unlocked >= 6},
    ]

    stage = next((s for s in STAGES if s["id"] == user.stage_id), STAGES[0])
    return {
        "streak_days": user.streak_days, "xp": user.xp, "coins": balance,
        "current_stage": stage, "unlocked_through": unlocked,
        "lessons_total": lessons_total, "lessons_today": lessons_today,
        "speaking_sessions": speaking_total,
        "daily_goal": {"target": 1, "progress": min(lessons_today, 1),
                       "claimed": bool(claimed)},
        "next_lesson": next_lesson,
        "achievements": achievements,
        "placement_done": user.placement_done,
    }


@router.post("/speaking")
def create_speaking(body: SpeakIn, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    words = [w for w in body.transcript.split() if w.strip()]
    fillers = sum(1 for w in words if w.lower().strip(".,!?") in
                  {"um", "uh", "erm", "like", "actually", "so"})
    minutes = max(body.duration_sec, 1) / 60
    wpm = round(len(words) / minutes) if body.duration_sec > 0 else None

    feedback = {
        "word_count": len(words),
        "filler_words": fillers,
        "estimated_wpm": wpm,
        "pace_hint": ("steady pace" if wpm and 90 <= wpm <= 160 else
                      "try slowing down a little" if wpm and wpm > 160 else
                      "try speaking a little faster" if wpm and wpm < 90 else None),
        "note": ("These are rough estimates from your transcript, not a perfect "
                 "pronunciation assessment. Speech feedback is guidance only."),
    }
    session = SpeakingSession(user_id=user.id, topic=body.topic[:160],
                              transcript=body.transcript[:10000],
                              word_count=len(words), duration_sec=body.duration_sec,
                              feedback=feedback)
    db.add(session)
    db.commit()

    allowed, today_count = speaking_reward_allowed_today(db, user)
    awarded = False
    if allowed and words:
        awarded = award(db, user, settings.COIN_SPEAKING, 8, "speaking_practice",
                        f"speak:{user.id}:{datetime.now(timezone.utc).date().isoformat()}:{today_count + 1}")
    touch_activity(db, user)
    return {"ok": True, "feedback": feedback, "coins_awarded": awarded,
            "coins": coin_balance(db, user.id),
            "daily_cap_note": None if allowed else
            f"Daily speaking reward cap reached ({settings.DAILY_SPEAKING_REWARD_CAP}/day). "
            "Practice still counts — rewards resume tomorrow."}


@router.get("/vocabulary")
def vocabulary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = []
    seen = set()
    for lesson in db.query(Lesson).order_by(Lesson.stage, Lesson.sort_order):
        for section in lesson.sections or []:
            if section.get("type") == "vocab":
                for v in section.get("items", []):
                    key = v["w"].lower()
                    if key not in seen:
                        seen.add(key)
                        items.append({"word": v["w"], "meaning": v["m"],
                                      "example": v.get("ex", ""),
                                      "stage": lesson.stage})
    return {"items": items}


@router.get("/saved-words")
def saved_words(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedWord).filter_by(user_id=user.id).order_by(SavedWord.id.desc()).all()
    return {"words": [{"id": r.id, "word": r.word, "meaning": r.meaning,
                       "example": r.example} for r in rows]}


@router.post("/saved-words")
def save_word(body: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    word = (body.get("word") or "").strip()[:80]
    if not word:
        raise HTTPException(400, "Word is required.")
    if db.query(SavedWord.id).filter_by(user_id=user.id, word=word).first():
        return {"ok": True, "message": "Already saved."}
    db.add(SavedWord(user_id=user.id, word=word,
                     meaning=(body.get("meaning") or "")[:300],
                     example=(body.get("example") or "")[:300]))
    db.commit()
    return {"ok": True}


@router.delete("/saved-words/{word_id}")
def delete_word(word_id: int, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    row = db.query(SavedWord).filter_by(id=word_id, user_id=user.id).first()
    if not row:
        raise HTTPException(404, "Not found.")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/daily-challenge")
def daily_challenge(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """One random unlocked lesson quiz — served fresh each call."""
    unlocked = _unlocked_through(db, user)
    pool = db.query(Lesson).filter(Lesson.stage <= unlocked).all()
    if not pool:
        raise HTTPException(404, "No lessons available yet.")
    lesson = random.choice(pool)
    return {"lesson_id": lesson.id, "title": lesson.title, "stage": lesson.stage,
            "quiz": [{"i": i, "q": q["q"], "options": q["options"]}
                     for i, q in enumerate(lesson.quiz)]}
