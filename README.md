# Nexus Communication Engine (NCE)

Provider-agnostic communications platform. MVP ships SMS delivery through
MediaTel; architecture is built so Voice, MMS, WhatsApp, Email, Virtual
Numbers, Wallet, Billing, and other modules can plug in later without
touching the core.

## Architecture

```
Clients (Web / Mobile / API)
            │
            ▼
    Nexus Communication Engine (FastAPI)
            │
   ┌────────┼────────┐
   │        │        │
  SMS    Numbers    Voice        <- only SMS implemented in MVP
   │        │        │
   └────────┼────────┘
            │
      Provider Layer              <- app/providers/ (base.py = contract)
     (MediaTel today)
            │
        External APIs
```

Key modules:
- `app/providers/` — provider abstraction (`base.py`) + MediaTel implementation
  (`mediatel.py`) + registry (`registry.py`). Add a new provider by writing
  one class implementing `SMSProvider` and registering it — nothing else
  changes.
- `app/services/sms_service.py` — the SMS Engine: validates, calls the
  provider, persists `Message` (history) + `ProviderLog` (raw audit trail).
- `app/models/` — `Message` (history/status) and `ProviderLog` (raw
  request/response per call).
- `app/api/v1/` — REST endpoints. New modules add one router file + one
  line in `router.py`.
- `app/core/` — config, DB session, logging, API-key auth. All
  environment-specific values live in `config.py`, sourced from `.env`.

## ⚠️ About the MediaTel integration

I could not find public MediaTel API documentation to confirm the real
endpoint paths, auth scheme, or request/response field names. The provider
module (`app/providers/mediatel.py`) is fully wired (retries, timeouts,
logging, error normalization) against a best-guess REST pattern (Bearer
token, POST JSON to `/api/v1/sms/send`), clearly flagged in that file's
docstring. It also has a **mock mode** (`MEDIATEL_MOCK_MODE=true`, the
default) that simulates realistic success/failure responses so the entire
pipeline — API → service → provider → DB — works and is testable today.

To finish the real integration once you have MediaTel's docs/Postman
collection: update `MEDIATEL_SEND_PATH` / `MEDIATEL_BALANCE_PATH` and the
two small `_build_send_payload` / `_parse_send_response` methods in that
file. Nothing else in the app needs to change.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Local dev works out of the box with SQLite (`DATABASE_URL=sqlite:///./nce.db`
in `.env.example`). For Postgres, set:
```
DATABASE_URL=postgresql+psycopg2://nce_user:nce_pass@localhost:5432/nce_db
```

## Run

```bash
uvicorn app.main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/v1/health

All `/api/v1/sms/*` endpoints require an `X-API-Key` header matching a
value in `NCE_API_KEYS` (comma-separated list in `.env`). `/health` is
intentionally open for load balancers/uptime monitors.

### Example: send an SMS (mock mode)

```bash
curl -X POST http://127.0.0.1:8000/api/v1/sms/send \
  -H "X-API-Key: change-me-local-dev-key" \
  -H "Content-Type: application/json" \
  -d '{"recipient": "+2348012345678", "message": "Hello from NCE"}'
```

## Database migrations

Table creation happens automatically on startup for local dev
convenience. For real deployments, use Alembic instead:

```bash
alembic upgrade head          # apply migrations
alembic revision --autogenerate -m "describe change"   # after model changes
```

## Tests

```bash
pytest -v
```

Tests run fully offline against an in-memory SQLite DB with MediaTel in
mock mode — no live credentials or network access needed. Covers: success
send, provider-failure path, input validation, missing-API-key rejection,
message retrieval, and health check.

## Deploying to Render

A `render.yaml` Blueprint is included — it provisions the web service and a
managed Postgres database together, wired to each other automatically.

1. Push this project to a GitHub (or GitLab/Bitbucket) repository.
2. In the Render dashboard: **New → Blueprint**, connect the repo. Render
   reads `render.yaml` and provisions both the `nexus-communication-engine`
   web service and the `nce-db` Postgres database.
3. Render will prompt you to fill in the vars marked `sync: false`:
   - `NCE_API_KEYS` — your real client API key(s), comma-separated
   - `MEDIATEL_BASE_URL` / `MEDIATEL_API_KEY` — once you have them from MediaTel
4. Leave `MEDIATEL_MOCK_MODE=true` until those MediaTel values are real —
   otherwise the service will try to call a placeholder URL and fail.
5. Deploy. Render builds with `pip install -r requirements.txt` and starts
   with `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (already set in
   `render.yaml` — Render assigns `$PORT` dynamically, so don't hardcode a
   port anywhere).
6. Once live, run migrations against the Render Postgres instance:
   ```bash
   DATABASE_URL="<external connection string from Render dashboard>" alembic upgrade head
   ```
   (`app.main`'s `Base.metadata.create_all` on startup will also create
   tables automatically if you skip this, but Alembic is the safer path
   for a real deployment you'll keep evolving.)

**Free-tier caveats to know going in:** free web services sleep after 15
minutes of inactivity (30–60s cold start on the next request), and free
Postgres databases are deleted after 90 days. Fine for testing the
MediaTel integration; for anything you need to stay up reliably, upgrade
the web service and database plans in the Render dashboard before relying
on it.

## Adding a new provider or channel

1. Add a class in `app/providers/` implementing `SMSProvider` (or a new
   base interface for a new channel type, e.g. `VoiceProvider`).
2. Register it in `app/providers/registry.py`.
3. If it's a new channel (not SMS), add the corresponding value to
   `ChannelType` in `app/models/enums.py` — the `Message` table already
   supports it.
4. Add endpoints under `app/api/v1/endpoints/` and one line in `router.py`.

No changes needed to existing providers, services, or clients.
