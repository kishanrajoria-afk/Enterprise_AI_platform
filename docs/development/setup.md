# Development setup

## Prerequisites

For direct-host development:

- Python 3.11 or newer (CI currently uses Python 3.12; Python 3.13 is also supported by
  the declared lower-bound metadata, subject to installed dependency/platform support).
- Node.js 22 and npm.
- Git.

For the complete local stack, install Docker Desktop with Docker Compose v2.

## Option A: run with Docker Compose

From the repository root:

```powershell
docker compose up --build
```

Compose starts PostgreSQL, Redis, RabbitMQ, SeaweedFS, API, worker, frontend, Prometheus,
Loki/Promtail, Tempo, and Grafana. The API runs Alembic migrations before starting.

| Service | Local URL / port |
| --- | --- |
| Frontend | `http://localhost:5173` |
| API | `http://localhost:8000` |
| Swagger UI | `http://localhost:8000/docs` |
| ReDoc | `http://localhost:8000/redoc` |
| PostgreSQL | `localhost:5432` |
| Redis | `localhost:6379` |
| RabbitMQ management UI | `http://localhost:15672` |
| S3-compatible SeaweedFS | `http://localhost:8333` |
| SeaweedFS admin UI | `http://localhost:12535` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3000` |
| Loki | `http://localhost:3100` |
| Tempo | `http://localhost:3200` |

Grafana's `admin`/`admin` credential is for local development only. Do not expose this
stack or reuse those credentials in a public deployment.

Stop containers and keep named volumes:

```powershell
docker compose down
```

`docker compose down -v` deletes named volume data (database, cache, broker, object
storage, and observability data); use only when you intend to reset local state.

## Option B: run without Docker

The repository's development backend configuration uses SQLite by default. This is
enough for frontend/API walkthroughs, but not a production-equivalent environment.
Object storage endpoints remain unavailable unless separately configured; Grafana,
Prometheus, Loki, Tempo, PostgreSQL, Redis, and RabbitMQ are not started.

### Backend terminal (PowerShell)

```powershell
Set-Location 'D:\projects\ai_plateform\code\backend'
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Use an installed Python launcher version (`py -0p` lists available versions); the project
requires Python 3.11 or newer. From the backend working directory, Pydantic Settings
loads `.env` and `.env.<ENVIRONMENT>` when present. The tracked `.env.development` is
local-development configuration, not a production secrets file. The default local
database is `backend/data/jkaiverse.db`.

### Frontend terminal

```powershell
Set-Location 'D:\projects\ai_plateform\code\frontend'
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `http://127.0.0.1:8000` by default.
Override local values using `VITE_API_BASE_URL` and `VITE_API_PROXY_TARGET` (see
`frontend/.env.example`).

### Sign-in for a local walkthrough

There is no seeded account. Register an account from the UI; then use that email and
password to sign in on later visits. On an empty database the first local account receives
the initial admin role. Microsoft Entra sign-in and email MFA require external deployment
configuration; local development does not configure SMTP by default.

## Backend configuration

Settings are defined in `backend/app/core/config.py`; names below map to environment
variables by uppercase field name.

| Variable | Development behavior / production note |
| --- | --- |
| `ENVIRONMENT` | Defaults to `development`; `production` activates required secret/dependency checks. |
| `DATABASE_URL` | Defaults to SQLite; production must use a PostgreSQL URL. |
| `CORS_ORIGINS` | Allowed browser origins; may be a JSON array or comma-separated values. |
| `JWT_SECRET`, `SESSION_SECRET` | Development placeholders exist; production requires non-placeholder secrets. |
| `JWT_ALGORITHM`, `ACCESS_TOKEN_MINUTES`, `SESSION_TTL_DAYS` | Access and session lifetime settings. |
| `SESSION_COOKIE_SAMESITE` | `lax`, `strict`, or `none`; production HTTPS is required for secure cookie behavior. |
| `API_KEY_PEPPER` | Used for API-key protection; production requires a secure value. |
| `CREDENTIAL_ENCRYPTION_KEY` | Used to encrypt provider/webhook secrets; keep stable and protected. |
| `CREDENTIAL_ENCRYPTION_PREVIOUS_KEYS` | Optional comma-separated list or JSON array for controlled key rotation. |
| `REDIS_URL`, `CACHE_TTL_SECONDS` | Redis is optional in development and required in production. |
| `RABBITMQ_URL` | Optional locally; required by production settings. SQL worker polling still supports recovery from missed wake-ups. |
| `WORKER_ENABLED` | Defaults true; enable embedded development worker. Set false on production API pods and run worker separately. |
| `METRICS_ENABLED`, `METRICS_PORT` | Prometheus metrics toggle and worker metrics port (default `8001`). API metrics route is `/metrics`. |
| `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT` | Service identity and optional OTLP/gRPC trace export endpoint. |
| `OBJECT_STORAGE_ENABLED`, `OBJECT_STORAGE_ENDPOINT`, `OBJECT_STORAGE_REGION`, `OBJECT_STORAGE_BUCKET`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY` | S3-compatible storage configuration; disabled by default locally and required in production. |
| `OBJECT_STORAGE_MAX_UPLOAD_BYTES` | Defaults to 25 MiB. |
| `MAX_REQUEST_BODY_BYTES` | Request-body limit, default 10 MiB. |
| `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`, `AUTH_RATE_LIMIT_REQUESTS` | Request throttling controls. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_STARTTLS` | Email OTP delivery settings. Configure before enabling MFA. |
| `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, `ENTRA_CLIENT_SECRET`, `ENTRA_REDIRECT_URI` | Configure all required OIDC values together. Also configure post-logout/success redirect values as needed. |
| `ENTRA_POST_LOGOUT_REDIRECT_URI`, `ENTRA_SUCCESS_REDIRECT_URI` | UI redirect destinations. |
| `WEBHOOK_ALLOWED_HOSTS` | Explicit allowlist (JSON array or comma-separated); production webhooks require HTTPS and an approved host. |

Never put production secrets in committed env files, chart values, tickets, or logs. For
production, use the deployment secret manager and provide the keys documented in the Helm
chart and README.

## Database migrations

Create a new migration after changing SQLAlchemy models:

```powershell
Set-Location 'D:\projects\ai_plateform\code\backend'
python -m alembic revision --autogenerate -m "describe change"
```

Review generated migration code; autogeneration is not a substitute for checking indexes,
constraints, data migration safety, and upgrade/downgrade behavior. Apply migrations:

```powershell
python -m alembic upgrade head
```

Deployment applies migrations through the Helm migration Job before the application rollout.

## Troubleshooting

- If `npm run dev` says a Vite plugin cannot be found, run `npm ci` in `frontend/`.
- If `docker` is not recognized, start Docker Desktop and confirm its CLI is on PATH; the
  direct-host mode does not require Docker.
- If `http://localhost:8000/` returns `{"detail":"Not Found"}`, use `/docs` for API docs
  and `http://localhost:5173` for the UI.
- If project or API requests fail, confirm the backend terminal is running and check its
  first traceback/error before retrying.
- If local state needs a reset, stop the backend and remove only the explicitly selected
  SQLite database file after backing up any data you want to keep.
