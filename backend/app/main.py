"""LINGORA AI — FastAPI application entry point.

Run:  uvicorn app.main:app --reload  (from backend/)
Docs: /docs  (OpenAPI)
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, SessionLocal, engine
from .routers import (
    account, admin, auth, community, economy, global_rank, learning, panda,
)
from .seed import seed

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.ENV == "production":
        if len(settings.SECRET_KEY) < 32 or settings.SECRET_KEY == "dev-only-secret-change-me":
            raise RuntimeError("Production requires a SECRET_KEY of at least 32 characters.")
        if settings.ADMIN_PASSWORD == "panda-admin-change-me":
            raise RuntimeError("Production requires a unique ADMIN_PASSWORD.")
        if not settings.CORS_ORIGINS or "*" in settings.CORS_ORIGINS:
            raise RuntimeError("Production CORS_ORIGINS must list trusted origins; wildcard is not allowed.")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="LINGORA AI API",
    version="1.0.0",
    description="Backend for LINGORA AI — AI-powered English learning platform. "
                "Learn Globally. Speak Confidently. Grow Together.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(learning.router, prefix=API_PREFIX)
app.include_router(panda.router, prefix=API_PREFIX)
app.include_router(economy.router, prefix=API_PREFIX)
app.include_router(global_rank.router, prefix=API_PREFIX)
app.include_router(account.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(community.router, prefix=API_PREFIX)


@app.get(f"{API_PREFIX}/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.ENV,
            "llm_configured": bool(settings.LLM_API_KEY)}


# Static frontend (SPA) — mounted last so API routes win.
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
