"""Password hashing (PBKDF2-HMAC-SHA256), signed session tokens, rate limiting."""
import base64
import hashlib
import hmac
import json
import os
import time
from collections import defaultdict, deque

from .config import settings

PBKDF2_ITERATIONS = 200_000


def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64d(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2${_b64e(salt)}${_b64e(dk)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_b64, dk_b64 = stored.split("$")
        if scheme != "pbkdf2":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), _b64d(salt_b64), PBKDF2_ITERATIONS)
        return hmac.compare_digest(_b64e(dk), dk_b64)
    except Exception:
        return False


def create_token(user_id: int, role: str) -> str:
    payload = {
        "uid": user_id,
        "role": role,
        "exp": int(time.time()) + settings.TOKEN_TTL_HOURS * 3600,
        "iat": int(time.time()),
    }
    body = _b64e(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64e(hmac.new(settings.SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def decode_token(token: str):
    """Return payload dict or None if invalid/expired."""
    try:
        body, sig = token.split(".")
        expected = _b64e(hmac.new(settings.SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(_b64d(body))
        if int(payload.get("exp", 0)) < time.time():
            return None
        return payload
    except Exception:
        return None


# --- Simple in-memory sliding-window rate limiter (per key) -----------------
_buckets: dict[str, deque] = defaultdict(deque)


def rate_limit(key: str, limit: int, window: int | None = None) -> bool:
    """Return True when the request is allowed, False when over the limit."""
    window = window or settings.RATE_WINDOW_SECONDS
    now = time.time()
    bucket = _buckets[key]
    while bucket and bucket[0] < now - window:
        bucket.popleft()
    if len(bucket) >= limit:
        return False
    bucket.append(now)
    return True
