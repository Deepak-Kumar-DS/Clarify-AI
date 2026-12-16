# Deployment guide — LINGORA AI

## 1. Local / VM deployment (bare metal)

```bash
git copy the folder to your server, then:
cd panda-ai
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
# edit .env: SECRET_KEY, ADMIN_PASSWORD, ENV=production, DATABASE_URL
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Put nginx/caddy in front with **HTTPS** (Let's Encrypt). Example nginx fragment:

```nginx
server {
  server_name panda.example.com;
  location / { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; }
}
```

## 2. Docker + PostgreSQL

```bash
SECRET_KEY=... docker compose up --build -d
```

Backups: `docker compose exec db pg_dump -U panda pandaai > backup.sql`

## 3. Production checklist

- [ ] `ENV=production` (excludes demo fixtures from stats/leaderboards)
- [ ] Strong unique `SECRET_KEY` (rotate to invalidate all sessions)
- [ ] Change `ADMIN_PASSWORD` immediately
- [ ] HTTPS enabled; restrict CORS origins in `app/main.py` (currently `*` for dev)
- [ ] `REQUIRE_EMAIL_VERIFICATION=true` + real SMTP/provider configured
- [ ] Set `LLM_API_KEY` for AI tutor (or accept the labelled rule-based engine)
- [ ] Review `docs/PRIVACY_POLICY.md` and `docs/TERMS.md` with a lawyer for your jurisdiction
- [ ] Configure backups (DB daily) and log rotation
- [ ] Rate limits reviewed (`AUTH_RATE_LIMIT`, `CHAT_RATE_LIMIT`)
- [ ] Coin reward values balanced (`COIN_*` env vars) before announcing rewards

## 4. Environment variables

All placeholders live in `.env.example`. Never commit `.env`.

## 5. Observability

- `GET /api/v1/health` — liveness probe
- Admin → Audit log — privileged actions
- Uvicorn access logs; ship to your log aggregator

## 6. Scaling notes

- SQLite is fine for a single node / evaluation; switch to PostgreSQL before multi-node
- Chat/history and leaderboard queries are indexed; add Redis only when measurement shows need
- Static frontend can be moved to a CDN by changing the `StaticFiles` mount
