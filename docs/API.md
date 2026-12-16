# LINGORA AI API

Base URL: `/api/v1` · Auth: `Authorization: Bearer <token>` · Errors: `{ "detail": "..." }`

## Auth (`/auth`)
| Method | Path | Body | Notes |
|---|---|---|---|
| POST | `/register` | `{email, password, display_name, native_language}` | Returns `{token, user}`; dev verification code when `REQUIRE_EMAIL_VERIFICATION=true` |
| POST | `/login` | `{email, password}` | Rate limited per IP |
| GET | `/me` | — | Current user |
| POST | `/verify-email` | `{email, code}` | Only active when verification is required |
| POST | `/forgot-password` | — | **503** honestly: no email provider configured |
| POST | `/logout` | — | Stateless; client discards token |

## Learning (`/learning`)
| Method | Path | Notes |
|---|---|---|
| GET | `/stages` | 10 stages + completion + unlock state (mastery = 60% rule) |
| GET | `/lessons?stage=` | Lesson list with progress |
| GET | `/lessons/{id}` | Full content; **quiz answers hidden until submitted** |
| POST | `/lessons/{id}/quiz` | `{answers:[int]}` → score, review, idempotent coin awards |
| POST | `/lessons/{id}/complete` | Requires quiz pass ≥70% (mastery, not time) |
| GET/POST | `/placement` | 8-question server-scored placement test |
| GET | `/summary` | Dashboard data (streak, XP, coins, next lesson, achievements) |
| POST | `/speaking` | `{topic, transcript, duration_sec}` → honest estimate feedback + capped coins |
| GET | `/vocabulary` | All lesson vocabulary (flashcards) |
| GET/POST/DELETE | `/saved-words` | Personal word bank |
| GET | `/daily-challenge` | Random unlocked quiz |

## Panda tutor (`/panda`)
| Method | Path | Notes |
|---|---|---|
| GET | `/status` | Honest capability report (`llm_configured`, voice engine) |
| POST | `/chat` | `{message, mode, scenario}` → `{reply, source: ai|tutor, corrections, hint_hi}` |
| GET/DELETE | `/history` | Conversation memory controls |
| GET | `/scenarios` | Roleplay scenario list |
| POST | `/roleplay/start` | `{scenario}` → in-role opener |

Voice (STT/TTS) is browser-side Web Speech API — no keys in frontend.

## Economy (`/economy`)
| Method | Path | Notes |
|---|---|---|
| GET | `/` | Balance, earned/spent, reward rules, non-cash disclaimer |
| GET | `/ledger` | Append-only transactions |
| GET | `/missions` | Daily goal + streak milestones |
| POST | `/claim` | `{kind:"daily_goal"}` — requires verified activity; once/day |
| GET | `/shop` | Items + owned flags |
| POST | `/shop/buy` | `{item_id}` — server checks balance, idempotent |

## Global (`/global`)
| Method | Path | Notes |
|---|---|---|
| GET | `/stats` | Real aggregates + `last_updated` + `demo_data_included` |
| GET | `/geography` | Public-learner tree; empty regions report zero |
| GET | `/leaderboard` | `category=coins|learning|consistency|speaking|course`, `period=daily|weekly|monthly|seasonal|all`, `level=world|continent|country|subdivision|city` + optional filters |
| GET | `/tournaments` | Designed events, honestly `status: planned` |

## Account (`/account`)
`GET/PUT /profile` · `GET /export` (full JSON) · `POST /delete-account {password}` ·
`GET/POST /support/tickets` · `GET /notifications`

## Community (`/community`)
`GET /groups` · `GET /posts?group_id=` · `POST /posts` (rate-limited) · `POST /posts/{id}/report`

## Admin (`/admin`) — role: admin, all audited
`GET /overview` · `GET /users?search=` · `POST /users/{id}/ban` ·
`POST /coins/adjust {user_id, amount, reason}` · `GET /tickets` · `PATCH /tickets/{id}` ·
`GET /content` · `GET /audit` · `GET /community`

## Health
`GET /health` → `{status, app, env, llm_configured}`
