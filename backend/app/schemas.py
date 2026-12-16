"""Pydantic request/response schemas for the versioned API."""
from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    policy_accepted: bool = False
    policy_version: str = ""
    email: str
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    native_language: str = "Hindi"


class LoginIn(BaseModel):
    policy_accepted: bool = False
    policy_version: str = ""
    email: str
    password: str


class VerifyEmailIn(BaseModel):
    email: str
    code: str


class PlacementIn(BaseModel):
    answers: list[int]


class QuizSubmitIn(BaseModel):
    answers: list[int]


class ChatIn(BaseModel):
    message: str = Field(max_length=4000)
    mode: str = "beginner"  # beginner | intermediate | advanced
    scenario: str = ""      # optional roleplay scenario id


class SpeakIn(BaseModel):
    topic: str = ""
    transcript: str = ""
    duration_sec: int = Field(default=0, ge=0, le=7200)


class ClaimIn(BaseModel):
    kind: str  # daily_goal


class ShopBuyIn(BaseModel):
    item_id: str


class ProfileIn(BaseModel):
    display_name: Optional[str] = None
    native_language: Optional[str] = None
    learning_goal: Optional[str] = None
    continent: Optional[str] = None
    country: Optional[str] = None
    subdivision: Optional[str] = None
    city: Optional[str] = None
    location_public: Optional[bool] = None
    leaderboard_public: Optional[bool] = None
    preferences: Optional[dict[str, Any]] = None


class TicketIn(BaseModel):
    kind: str = "help"
    subject: str = Field(default="", max_length=200)
    body: str = Field(max_length=5000)


class PostIn(BaseModel):
    group_id: int
    body: str = Field(min_length=1, max_length=4000)


class AdminAdjustIn(BaseModel):
    user_id: int
    amount: int = Field(ge=-10_000, le=10_000)
    reason: str = Field(min_length=3, max_length=120)


class AdminTicketIn(BaseModel):
    status: str
