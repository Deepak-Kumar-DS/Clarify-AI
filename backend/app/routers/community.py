"""Community API: groups, posts, reporting — moderated and privacy-safe."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Group, Post, User
from ..schemas import PostIn

router = APIRouter(prefix="/community", tags=["community"])


@router.get("/groups")
def groups(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Group).order_by(Group.id).all()
    out = []
    for g in rows:
        count = db.query(Post.id).filter_by(group_id=g.id).count()
        out.append({"id": g.id, "name": g.name, "description": g.description,
                    "posts": count})
    return {"groups": out}


@router.get("/posts")
def posts(group_id: int | None = None, user: User = Depends(get_current_user),
          db: Session = Depends(get_db)):
    q = db.query(Post, User.display_name).join(User, User.id == Post.user_id).order_by(
        Post.id.desc())
    if group_id:
        q = q.filter(Post.group_id == group_id)
    rows = q.limit(100).all()
    return {"posts": [{"id": p.id, "group_id": p.group_id, "author": name,
                       "is_demo_author": u.is_demo if (u := db.get(User, p.user_id)) else False,
                       "body": p.body, "report_count": p.report_count,
                       "created_at": p.created_at.isoformat()}
                      for p, name in rows]}


@router.post("/posts")
def create_post(body: PostIn, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    group = db.get(Group, body.group_id)
    if not group:
        raise HTTPException(404, "Group not found.")
    # Simple anti-spam: one post per 20 seconds per user
    from datetime import datetime, timedelta, timezone
    recent = db.query(Post.id).filter(
        Post.user_id == user.id,
        Post.created_at >= datetime.now(timezone.utc) - timedelta(seconds=20)).first()
    if recent:
        raise HTTPException(429, "You are posting too quickly — take a breath!")
    post = Post(group_id=body.group_id, user_id=user.id, body=body.body.strip()[:4000])
    db.add(post)
    db.commit()
    return {"ok": True, "id": post.id}


@router.post("/posts/{post_id}/report")
def report_post(post_id: int, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(404, "Post not found.")
    post.report_count = (post.report_count or 0) + 1
    db.commit()
    return {"ok": True,
            "message": "Reported. Moderators review reported posts in the admin queue."}
