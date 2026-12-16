# Known limitations — LINGORA AI (honest scope boundary)

This build delivers a working vertical slice of the full specification. Nothing below
is presented as working in the UI — every gap is either labelled in-app or absent by design.

## Not implemented (labelled "planned" in the UI)

1. **Advertiser portal / ad serving** — workflow designed on the Ads page; no campaigns,
   no ad inventory, no billing. No fake ads or metrics are shown anywhere.
2. **Tournaments** — event catalogue served with `status: "planned"`; no live events,
   no matching engine, no prize logic (never cash/chance-based).
3. **Live classes, teachers, assignments** — out of scope for this milestone.
4. **Push/email notifications** — in-app notifications derive only from real ticket
   updates; no delivery channel is configured.
5. **Advanced moderation queues** — posts can be reported and admins can view the queue;
   automated spam/age classifiers are not included.
6. **3D rigged mascot with real lip-sync** — the mascot is an original SVG character with
   a real CSS/JS state machine (idle, blink, listen, think, speak, celebrate, sleep).
   Mouth movement is approximated during TTS; the app never claims a live 3D lip-sync.
7. **Offline lessons / downloads** — lessons require the API (service worker not included).
8. **Institutional/school accounts, certificates registry** — printable course certificate
   exists; no public verification registry.
9. **OAuth / two-factor login** — email+password only (spec marks these optional/later).
10. **Device settings sync** — theme/text/voice preferences are per-device (localStorage);
    learning progress syncs via the account.

## Honest dependencies

| Capability | Requirement |
|---|---|
| Voice input (STT) | Browser Web Speech API (Chrome/Edge best; Firefox/Safari vary). Typed fallback always available. |
| Voice output (TTS) | Browser speechSynthesis |
| AI tutor replies | `LLM_API_KEY` (OpenAI-compatible endpoint) — otherwise the rule-based tutor engine runs, labelled "Tutor engine" |
| Email verification/reset | Email provider not configured; dev code shown in development, password reset returns 503 with explanation |
| PostgreSQL | Optional — SQLite default for zero-config start |

## Data honesty decisions

- **Verified learning hours** currently count recorded speaking-session duration only.
  Other activity timing is not instrumented — the stats page says so.
- Demo fixtures (14 learners, community posts) are excluded when `ENV=production`,
  flagged with a "demo" badge in development, and never described as real live users.
- Antarctica and empty regions show zero/no-activity — never fabricated numbers.
- Speaking feedback is explicitly labelled an estimate, not a pronunciation certification.

## Security notes for production

- CORS is `*` for development convenience — restrict it (see DEPLOYMENT.md).
- Rate limiting is in-memory (per-process); move to Redis for multi-node deployments.
- The default `SECRET_KEY` and admin password must be changed.
- Privacy Policy and Terms are **templates requiring legal review** for your jurisdiction.
