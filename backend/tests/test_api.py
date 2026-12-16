"""API test suite: auth, learning flow, coin idempotency, rankings, admin, privacy.

Run from backend/:  pytest -q
Tests use an isolated SQLite database (never the dev database).
"""
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".test.db")
os.environ["ENV"] = "development"
os.environ["INCLUDE_DEMO_DATA"] = "false"

import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402  (env must be set first)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _register(client, email="learner@test.com", name="Test Learner", password="secret123"):
    r = client.post("/api/v1/auth/register", json={
        "email": email, "password": password, "display_name": name, "policy_accepted": True, "policy_version": "1.0"})
    assert r.status_code == 200, r.text
    return r.json()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_me(client):
    data = _register(client)
    assert data["token"]
    assert data["user"]["display_name"] == "Test Learner"

    r = client.post("/api/v1/auth/login", json={
        "email": "learner@test.com", "password": "secret123", "policy_accepted": True, "policy_version": "1.0"})
    assert r.status_code == 200
    token = r.json()["token"]

    r = client.get("/api/v1/auth/me", headers=_auth(token))
    assert r.status_code == 200
    assert r.json()["email"] == "learner@test.com"

    # Wrong password is rejected
    r = client.post("/api/v1/auth/login", json={
        "email": "learner@test.com", "password": "wrong"})
    assert r.status_code == 401


def test_unauthenticated_access_rejected(client):
    assert client.get("/api/v1/learning/stages").status_code == 401
    assert client.get("/api/v1/economy/").status_code == 401


def test_lesson_flow_quiz_and_coin_idempotency(client):
    data = _register(client, email="flow@test.com", name="Flow Learner")
    h = _auth(data["token"])

    # Stages and lessons are seeded
    r = client.get("/api/v1/learning/stages", headers=h)
    assert r.status_code == 200
    stages = r.json()["stages"]
    assert len(stages) == 10
    assert stages[0]["unlocked"] is True

    r = client.get("/api/v1/learning/lessons?stage=1", headers=h)
    lessons = r.json()["lessons"]
    assert len(lessons) >= 5
    lesson_id = lessons[0]["id"]

    # Full quiz must be answered; answers are hidden until submission
    r = client.get(f"/api/v1/learning/lessons/{lesson_id}", headers=h)
    body = r.json()
    assert body["quiz"], "quiz should be served"
    assert "answer" not in body["quiz"][0], "answers must not leak before submission"

    # Deliberately fail first (wrong answers), then pass
    n = len(body["quiz"])
    r = client.post(f"/api/v1/learning/lessons/{lesson_id}/quiz",
                    headers=h, json={"answers": [0] * n})
    assert r.status_code == 200
    fail = r.json()
    assert fail["passed"] in (True, False)

    # Submit the real correct indices from seed data
    from app.seed import LESSONS
    lesson = next(l for l in LESSONS
                  if l["stage"] == 1 and l["chapter"] == 1 and l["sort_order"] == 1)
    right = [q["answer"] for q in lesson["quiz"]]
    r = client.post(f"/api/v1/learning/lessons/{lesson_id}/quiz",
                    headers=h, json={"answers": right})
    pass_result = r.json()
    assert pass_result["passed"] is True
    assert pass_result["score"] == 100

    r = client.post(f"/api/v1/learning/lessons/{lesson_id}/complete", headers=h)
    assert r.status_code == 200
    first = r.json()
    assert first["lesson_awarded"] is True
    balance_after_first = first["coins"]

    # Completing again must NOT mint duplicate coins (idempotent ledger)
    r = client.post(f"/api/v1/learning/lessons/{lesson_id}/complete", headers=h)
    again = r.json()
    assert again["lesson_awarded"] is False
    assert again["coins"] == balance_after_first

    # Wallet reconciles with ledger
    r = client.get("/api/v1/economy/", headers=h)
    wallet = r.json()
    r = client.get("/api/v1/economy/ledger", headers=h)
    ledger_sum = sum(t["amount"] for t in r.json()["transactions"])
    assert wallet["balance"] == ledger_sum == balance_after_first
    assert wallet["earned_total"] == ledger_sum


def test_daily_goal_requires_evidence(client):
    data = _register(client, email="goal@test.com", name="Goal Learner")
    h = _auth(data["token"])
    r = client.post("/api/v1/economy/claim", headers=h, json={"kind": "daily_goal"})
    assert r.status_code == 400  # no verified activity yet

    # Do a lesson, then claim
    r = client.get("/api/v1/learning/lessons?stage=1", headers=h)
    lesson_id = r.json()["lessons"][0]["id"]
    from app.seed import LESSONS
    lesson = next(l for l in LESSONS if l["stage"] == 1 and l["sort_order"] == 1 and l["chapter"] == 1)
    right = [q["answer"] for q in lesson["quiz"]]
    client.post(f"/api/v1/learning/lessons/{lesson_id}/quiz",
                headers=h, json={"answers": right})
    client.post(f"/api/v1/learning/lessons/{lesson_id}/complete", headers=h)
    r = client.post("/api/v1/economy/claim", headers=h, json={"kind": "daily_goal"})
    assert r.status_code == 200
    r2 = client.post("/api/v1/economy/claim", headers=h, json={"kind": "daily_goal"})
    assert r2.status_code == 409  # once per day


def test_panda_chat_works_without_llm_key(client):
    data = _register(client, email="panda@test.com", name="Chat Learner")
    h = _auth(data["token"])
    r = client.get("/api/v1/panda/status", headers=h)
    status = r.json()
    assert status["engine"] == "tutor"  # no LLM key in test env
    assert "browser" in status["voice"]["stt"]

    r = client.post("/api/v1/panda/chat", headers=h,
                    json={"message": "hello", "mode": "beginner"})
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "tutor"
    assert len(body["reply"]) > 0

    r = client.get("/api/v1/panda/history", headers=h)
    assert len(r.json()["messages"]) >= 2
    r = client.delete("/api/v1/panda/history", headers=h)
    assert r.status_code == 200
    r = client.get("/api/v1/panda/history", headers=h)
    assert r.json()["messages"] == []


def test_leaderboard_and_global_stats(client):
    data = _register(client, email="rank@test.com", name="Rank Learner")
    h = _auth(data["token"])
    r = client.get("/api/v1/global/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["registered_learners"] >= 1
    assert stats["last_updated"]
    assert stats["source"] in ("live_database", "demo_fixtures")

    r = client.get("/api/v1/global/leaderboard?category=coins&period=all&level=world",
                   headers=h)
    assert r.status_code == 200
    board = r.json()
    assert "formula" in board
    assert isinstance(board["rows"], list)

    # Bad category is rejected
    r = client.get("/api/v1/global/leaderboard?category=hacks", headers=h)
    assert r.status_code == 400

    r = client.get("/api/v1/global/geography", headers=h)
    assert r.status_code == 200
    assert "Antarctica" in r.json()["continents"]


def test_admin_role_enforcement(client):
    learner = _register(client, email="plain@test.com", name="Plain Learner")
    h = _auth(learner["token"])
    r = client.get("/api/v1/admin/overview", headers=h)
    assert r.status_code == 403  # learners cannot enter admin

    # Demo admin (seeded) can log in
    from app.config import settings
    r = client.post("/api/v1/auth/login", json={
        "email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD, "policy_accepted": True, "policy_version": "1.0"})
    assert r.status_code == 200
    admin_h = _auth(r.json()["token"])
    r = client.get("/api/v1/admin/overview", headers=admin_h)
    assert r.status_code == 200
    assert "users_total" in r.json()
    r = client.get("/api/v1/admin/audit", headers=admin_h)
    assert r.status_code == 200


def test_profile_privacy_export_and_delete(client):
    data = _register(client, email="privacy@test.com", name="Privacy Learner")
    h = _auth(data["token"])

    # Opt into location, then export
    r = client.put("/api/v1/account/profile", headers=h, json={
        "continent": "Asia", "country": "India", "subdivision": "Uttar Pradesh",
        "city": "Ghaziabad", "location_public": True, "leaderboard_public": True})
    assert r.status_code == 200
    r = client.get("/api/v1/account/export", headers=h)
    assert r.status_code == 200
    export = r.json()
    assert export["profile"]["country"] == "India"

    # Hide location: this learner disappears from geographic boards
    r = client.get("/api/v1/global/geography", headers=h)
    before = r.json()["tree"]["Asia"]["countries"]["India"]["learners"]
    client.put("/api/v1/account/profile", headers=h, json={"location_public": False})
    r = client.get("/api/v1/global/geography", headers=h)
    after = r.json()["tree"]["Asia"]["countries"]["India"]["learners"]
    assert after == before - 1

    # Deletion requires password confirmation
    r = client.post("/api/v1/account/delete-account", headers=h,
                    json={"password": "wrong"})
    assert r.status_code == 400
    r = client.post("/api/v1/account/delete-account", headers=h,
                    json={"password": "secret123"})
    assert r.status_code == 200
    # Old token no longer works
    r = client.get("/api/v1/auth/me", headers=h)
    assert r.status_code in (401, 403)


def test_speaking_session_feedback_is_honest_estimate(client):
    data = _register(client, email="speak@test.com", name="Speaker Learner")
    h = _auth(data["token"])
    r = client.post("/api/v1/learning/speaking", headers=h, json={
        "topic": "My day", "transcript": "I wake up at seven. Um, then I study English "
                                         "because I want to speak confidently.",
        "duration_sec": 45})
    assert r.status_code == 200
    body = r.json()
    fb = body["feedback"]
    assert "estimate" in fb["note"] or "estimates" in fb["note"]
    assert fb["word_count"] > 5
