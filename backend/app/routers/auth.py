"""Auth API: registration, login, session, email verification, password reset."""
import hashlib
import hmac
import re

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import User, UserPolicyAcceptance
from ..schemas import LoginIn, RegisterIn, VerifyEmailIn
from ..security import create_token, hash_password, rate_limit, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

POLICY_VERSION = "1.0"


def _record_policy_acceptance(body, request, user, db):
    if not body.policy_accepted or body.policy_version != POLICY_VERSION:
        raise HTTPException(400, "Please read and accept the current Clarify AI User Policy to continue.")
    existing = db.query(UserPolicyAcceptance.id).filter_by(
        user_id=user.id, policy_version=POLICY_VERSION
    ).first()
    if not existing:
        db.add(UserPolicyAcceptance(
            user_id=user.id, policy_version=POLICY_VERSION,
            ip_address=_client_ip(request)[:64],
            user_agent=request.headers.get("user-agent", "")[:500]
        ))
        db.commit()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _user_out(user: User, db: Session) -> dict:
    from ..services import coin_balance
    return {
        "id": user.id, "email": user.email, "display_name": user.display_name,
        "role": user.role, "native_language": user.native_language,
        "learning_goal": user.learning_goal, "stage_id": user.stage_id,
        "placement_done": user.placement_done, "xp": user.xp,
        "streak_days": user.streak_days, "coins": coin_balance(db, user.id),
        "leaderboard_public": user.leaderboard_public,
        "location_public": user.location_public,
        "continent": user.continent, "country": user.country,
        "subdivision": user.subdivision, "city": user.city,
        "preferences": user.preferences or {},
        "is_demo": user.is_demo,
    }


def verification_code(email: str) -> str:
    """Deterministic dev code — no email provider is configured by default."""
    digest = hmac.new(settings.SECRET_KEY.encode(), email.lower().encode(), hashlib.sha256).hexdigest()
    return digest[:6].upper()


@router.post("/register")
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if not rate_limit(f"reg:{_client_ip(request)}", settings.AUTH_RATE_LIMIT):
        raise HTTPException(429, "Too many attempts. Please wait a minute and try again.")
    if not body.policy_accepted or body.policy_version != POLICY_VERSION:
        raise HTTPException(400, "Please accept the current Clarify AI User Policy.")
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "Please enter a valid email address.")
    if db.query(User.id).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists.")
    if len(body.password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters.")

    user = User(
        email=email, password_hash=hash_password(body.password),
        display_name=body.display_name.strip()[:80] or "Learner",
        native_language=body.native_language or "Hindi",
        email_verified=not settings.REQUIRE_EMAIL_VERIFICATION,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    _record_policy_acceptance(body, request, user, db)

    out = {"token": create_token(user.id, user.role), "user": _user_out(user, db)}
    if settings.REQUIRE_EMAIL_VERIFICATION and settings.ENV != "production":
        # Honest handling: no email provider is configured, so the code is returned
        # in development only. Configure an email provider for production.
        out["verification_code"] = verification_code(email)
        out["dev_note"] = ("No email provider is configured. In development the code "
                           "is returned here; configure SMTP in production.")
    return out


@router.post("/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    if not rate_limit(f"login:{_client_ip(request)}", settings.AUTH_RATE_LIMIT):
        raise HTTPException(429, "Too many attempts. Please wait a minute and try again.")
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    if user.is_banned:
        raise HTTPException(403, "This account is suspended. Contact support.")
    _record_policy_acceptance(body, request, user, db)
    from ..services import touch_activity
    from datetime import datetime, timezone
    user.last_seen_at = datetime.now(timezone.utc)
    db.commit()
    touch_activity(db, user)
    return {"token": create_token(user.id, user.role), "user": _user_out(user, db)}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _user_out(user, db)


@router.post("/verify-email")
def verify_email(body: VerifyEmailIn, db: Session = Depends(get_db)):
    if not settings.REQUIRE_EMAIL_VERIFICATION:
        return {"ok": True, "message": "Email verification is not required in this configuration."}
    email = body.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(404, "Account not found.")
    if hmac.compare_digest(body.code.strip().upper(), verification_code(email)):
        user.email_verified = True
        db.commit()
        return {"ok": True, "message": "Email verified."}
    raise HTTPException(400, "Invalid verification code.")


@router.post("/forgot-password")
def forgot_password(request: Request, db: Session = Depends(get_db)):
    if not rate_limit(f"forgot:{_client_ip(request)}", settings.AUTH_RATE_LIMIT):
        raise HTTPException(429, "Too many attempts. Please wait a minute.")
    # Honest response: email delivery is not configured in this build.
    raise HTTPException(
        503,
        "Password reset by email is not available yet: no email provider is configured. "
        "An administrator can reset your password, or configure SMTP and set "
        "REQUIRE_EMAIL_VERIFICATION=true. See README.md.",
    )


@router.post("/logout")
def logout():
    # Stateless signed tokens: the client discards the token.
    return {"ok": True, "message": "Session ended on this device."}
