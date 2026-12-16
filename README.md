# 🐼 LINGORA AI

**Learn Globally. Speak Confidently. Grow Together.**

A complete, mobile-first English learning platform: structured curriculum, speaking lab,
animated Panda tutor, Panda Coins economy, geographic leaderboards, community, and an
admin control centre.

> Permanent creator credit on every screen: **Developed by Deepak Kumar**

---

## What's in this package

```
panda-ai/
├── backend/            # Python FastAPI + SQLAlchemy API
│   ├── app/            # routers, models, seed curriculum, tutor engine
│   ├── tests/          # pytest suite (9 tests)
│   └── requirements.txt
├── frontend/           # HTML5 + CSS3 + modular vanilla JavaScript (SPA/PWA)
│   ├── index.html      # shared app shell (fixed credit + bottom nav)
│   ├── css/            # design tokens + components (light/dark)
│   └── js/             # api, store, mascot, router, page modules
├── docs/               # API reference, deployment, privacy, terms, limitations
│   └── reference/      # Original product specification PDF
├── .env.example        # all configuration placeholders
├── Dockerfile
└── docker-compose.yml  # app + PostgreSQL
```

## Quick start (no Docker needed)

```bash
cd panda-ai
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env            # optional — defaults work out of the box
cd backend
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** — the API and frontend are served together.

The frontend is installable as a PWA on supported browsers. Its service worker caches the app shell and static assets only; authenticated API responses, profile data, and learning records are deliberately never cached.

- API docs: http://localhost:8000/docs
- First run creates `backend/panda_ai.db` (SQLite) and seeds the curriculum.

### Demo accounts (development fixtures — clearly flagged in the UI)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@panda.ai` | `panda-admin-change-me` (change via `.env`) |
| Learner | `demo.aarav@panda.ai` | `demo-pass-123` (14 sample learners) |

Demo fixtures are **excluded from live statistics when `ENV=production`** and labelled
"demo" everywhere they appear. They exist so leaderboards/geography can be tested.

## Docker (production-style, PostgreSQL)

Before starting, create a `.env` file and set `SECRET_KEY`, `ADMIN_PASSWORD`, `ADMIN_EMAIL`, `POSTGRES_PASSWORD`, and `CORS_ORIGINS` to your own secure values. Production mode intentionally refuses placeholder credentials.

```bash
cd panda-ai
SECRET_KEY=$(python3 -c "import secrets;print(secrets.token_urlsafe(48))")
docker compose up --build
```

App: http://localhost:8000 · DB: postgres:16 in `pgdata` volume.

## Tests

```bash
cd backend && python -m pytest -q
```

Covers: auth, coin ledger idempotency, quiz flow, daily-goal anti-double-claim,
Panda chat without an LLM key, leaderboard validation, admin role enforcement,
location privacy, account deletion, honest speaking feedback.

---

## Feature status — honest inventory

### ✅ Fully working (no external keys required)
- Email/password auth (PBKDF2 hashing, signed tokens, rate limiting, email-verification
  flow, honest "no email provider" state for password reset)
- Onboarding, 8-question **server-scored placement test**
- **10-stage curriculum** with 22 real seed lessons (sections, vocab, exercises, quizzes),
  mastery-based unlocking (60% rule), persisted progress
- Lesson player: vocab cards + save-words, reveal exercises, quizzes scored server-side,
  browser TTS "listen to lesson"
- **Panda AI chat room**: beginner/intermediate/advanced modes, gentle corrections with
  explanations, Hindi hints for beginners, conversation memory + clear control,
  roleplay scenarios (restaurant, airport, interview, doctor…), post-session reports
- **Speaking lab**: browser SpeechRecognition + honest estimate feedback (word count,
  fillers, WPM) with daily reward caps; typed alternative always available
- Listening lab, flashcards, 3 mini-games, daily challenge (server-scored)
- **Panda Coins**: append-only server ledger, idempotent awards, daily-goal claims,
  streak milestones, coin shop (outfits change the Panda, themes recolour the app)
- **Panda World**: real aggregated stats with `last_updated`, World→continent→country→
  subdivision drill-down, 5 leaderboard categories × 5 periods, privacy controls
  (location opt-in, leaderboard opt-out), honest empty states, tournaments marked "planned"
- Community groups/posts/reporting, Career academy + printable certificate
  (criteria-based, no accreditation claims), support tickets, feedback/suggest/report
- Profile: settings (theme, text size, speech speed, reduced motion, UI language),
  privacy centre, **data export (JSON)**, **account deletion**, notifications
- Admin control centre: overview, user search + ban, audited coin adjustment,
  ticket queue, content counts, audit log
- Installable PWA shell with offline static-asset caching (API/personal data are never cached).
- Production startup guard: rejects weak secrets/default admin password/wildcard CORS.
- Design system: navy/teal + cream + sky + gold, light/dark, responsive 5-item nav,
  accessibility basics (focus states, reduced motion, scalable text)
- **Fixed “Developed by Deepak Kumar” footer on every screen** (safe-area aware,
  non-dismissible, via the shared shell)

### 🔌 Optional integrations (require configuration)
| Integration | What to do |
|---|---|
| **LLM-powered tutor** | Set `LLM_API_KEY` (+ `LLM_BASE_URL`, `LLM_MODEL`) — OpenAI-compatible. Until then the built-in **rule-based tutor engine** runs and is labelled as such. |
| **Email** | Configure SMTP/provider + `REQUIRE_EMAIL_VERIFICATION=true` for real verification/reset emails. |
| **PostgreSQL** | Set `DATABASE_URL` or use docker-compose (default is SQLite). |

### 🚧 Designed / labelled "planned" in the UI (not implemented)
Advertiser portal & ad serving · tournaments activation · live classes/teacher dashboards ·
moderation queues beyond reporting · notifications push/email · 3D rigged mascot
(current mascot is a real SVG/CSS animation, labelled as such — no fake lip-sync claims).

See `docs/KNOWN_LIMITATIONS.md` for the full list.

## Configuration highlights

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | SQLite file | PostgreSQL-ready |
| `SECRET_KEY` | dev value | **Change in production** |
| `LLM_API_KEY` | empty | Enables AI tutor |
| `ENV` | development | `production` excludes demo fixtures |
| `COIN_*` | see `.env.example` | Reward balancing |

## Documentation

- `docs/API.md` — endpoint reference
- `docs/DEPLOYMENT.md` — production checklist
- `docs/PRIVACY_POLICY.md` / `docs/TERMS.md` — **templates requiring legal review
  for your jurisdiction before launch**
- `docs/KNOWN_LIMITATIONS.md` — honest scope boundary

## Design & fairness rules implemented

- Coins: server-authoritative, append-only, idempotent — the browser never sets balances
- Leaderboards document their formulas; coin rank ≠ skill rank; no ranking by app-open time
- Global numbers are aggregated from real records; demo data flagged, never called "live"
- No GPS: location is manual, opt-in, hideable; city visibility is opt-in
- AI feedback presented as educational estimates — never as official certification
- Every control either works, explains why it's disabled, or says "planned"

---
**Developed by Deepak Kumar** · Tagline: *Learn Globally. Speak Confidently. Grow Together.*
