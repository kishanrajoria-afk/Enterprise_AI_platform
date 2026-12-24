# JKAIVerse

JKAIVerse is a full-stack AI platform for projects, workflows, agents, models, and platform operations.

## Structure

- `frontend/` — React and Vite application
- `backend/` — FastAPI application
- `infrastructure/` — Docker, Compose, Kubernetes, and infrastructure configuration
- `docs/` — architecture and developer documentation
- `scripts/` — repository automation

## Documentation

Start at [docs/README.md](docs/README.md) for the API reference, architecture and
requirements, local setup, and testing/delivery guides.

## Local development

```powershell
docker compose up --build
```

Compose starts PostgreSQL, Redis, RabbitMQ, SeaweedFS, the FastAPI backend, a separate
execution worker, and the Vite frontend. SeaweedFS provides persistent S3-compatible
storage and creates the `jkaiverse` bucket on startup. The backend applies Alembic
migrations before starting.

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- S3 endpoint: http://localhost:8333
- SeaweedFS admin UI: http://localhost:12535

Stop services while preserving local data with `docker compose down`; add `-v` only when
you intentionally want to delete local database, cache, broker, and object-storage data.

For running services directly on the host instead, `make backend-dev` and
`make frontend-dev` remain available. Configure `VITE_API_BASE_URL` and
`VITE_API_PROXY_TARGET` from [frontend/.env.example](frontend/.env.example) as needed.

## Tests

```powershell
make backend-test
make backend-lint
make backend-format-check
make backend-typecheck
make frontend-test
make frontend-build
make frontend-e2e
```

The backend tests include unit and OpenAPI contract cases. CI runs the API suite
against both SQLite and PostgreSQL, then runs a PostgreSQL custom-format backup and
restore round trip into a temporary database. Frontend component tests use Vitest;
browser E2E tests use Playwright, mock authentication responses, and run an axe-core
WCAG audit on the mobile workspace. The E2E command requires the Playwright Chromium
browser to be installed (`npx playwright install chromium`).

## Navigation and accessibility

Use **Ctrl+K** (or **Command+K** on macOS) to search routes and projects; use the arrow
keys and Enter to select a result. Favorites and recently visited resources are saved
in the current browser profile. The navigation menu adapts to mobile screens, and
favorite changes can be undone from the notification toast. Sign-out requires
confirmation.

Database backup and restore scripts use PostgreSQL's standard `PGHOST`, `PGPORT`,
`PGUSER`, `PGPASSWORD`, and `PGDATABASE` environment variables:

```bash
bash scripts/postgres-backup.sh /secure/path/jkaiverse.dump
RESTORE_TARGET_DATABASE=jkaiverse_restore bash scripts/postgres-restore.sh /secure/path/jkaiverse.dump
PGDATABASE=jkaiverse bash scripts/test-postgres-backup-restore.sh
```

Restore requires an existing empty target database and refuses to use the configured
source database as its target. Store backup files in protected storage and validate
restore procedures against an isolated database before relying on them operationally.

## Observability

The API and execution worker emit structured JSON logs to stdout. Request and trace IDs are
returned in `X-Request-ID` and `X-Trace-ID`; active OpenTelemetry trace/span IDs are added to log
records, and workflow execution trace context is propagated from the API into worker
spans. Configure `OTEL_EXPORTER_OTLP_ENDPOINT` to export traces over OTLP/gRPC.
Prometheus metrics are available at `/metrics` on the API and on the worker metrics
port (default `8001`). The API exports HTTP request counts/latency; both processes
export workflow and model-call metrics where those operations run.

Health endpoints are `/api/v1/health/live`, `/api/v1/health/ready`, and
`/api/v1/health/startup`. Readiness checks database connectivity, while liveness
only indicates that the API process is responsive.

`docker compose up --build` also starts Prometheus, Loki/Promtail, Tempo, and Grafana:

- Grafana: http://localhost:3000 (development login `admin` / `admin`)
- Prometheus: http://localhost:9090
- Loki: http://localhost:3100
- Tempo: http://localhost:3200

Grafana provisions Prometheus, Loki, Tempo, and the JKAIVerse overview dashboard.
Loki keeps trace IDs as structured log fields rather than high-cardinality labels;
the datasource links log trace IDs to Tempo. For Kubernetes, configure
`observability.otlpEndpoint`; Prometheus-compatible discovery reads the scrape
annotations on backend and worker pods.

## Database and configuration

Docker Compose uses PostgreSQL, Redis, RabbitMQ, and SeaweedFS for persistent
S3-compatible object storage. Direct host development can still use the local SQLite
compatibility database. PostgreSQL is required when
`ENVIRONMENT=production`.

Copy [backend/.env.example](backend/.env.example) for a template. Environment-specific
configuration is also available at [backend/.env.development](backend/.env.development)
and [backend/.env.production.example](backend/.env.production.example). Production secrets
should be supplied through the deployment secret manager or process environment rather
than checked into source control.

The backend `.env.example` contains placeholders only. Redis and RabbitMQ URLs, object
storage access keys, and application secrets must be supplied through environment-specific
configuration or a secret manager.

Create or update the database schema through Alembic:

```powershell
cd backend
python -m alembic upgrade head
```

## Workflow and agent executions

Execution state remains durable in PostgreSQL. RabbitMQ carries wake-up notifications;
workers poll the database as a recovery path for scheduled jobs, retries, and missed
notifications. Local Compose runs a separate worker; set `WORKER_ENABLED=false` on API
pods and run `python -m app.worker` in worker pods. Workflow configuration is immutable
by version: publish a version at
`POST /api/v1/workflows/{workflow_id}/versions`, then enqueue it at
`POST /api/v1/workflows/{workflow_id}/executions`. Agents enqueue through
`POST /api/v1/agents/{agent_id}/executions`.

Executions support scheduled start times, idempotency keys, bounded retries, cancellation,
and resume after failure or cancellation. Inspect execution status, step history, logs,
traces, and artifacts under `/api/v1/executions/{execution_id}`. Agent runtime settings at
`/api/v1/agents/{agent_id}/runtime` control an allowlist of registered tools, memory,
guardrails, approval requirements, and step/runtime/tool-call budgets. Human approvals
use `/api/v1/executions/{execution_id}/approval`.

The built-in tools are `echo`, `set_value`, `wait`, `fail`, and `approval`. Tool execution
is allowlisted; add integrations by registering a server-side tool handler rather than
executing arbitrary code from workflow definitions. Tool handlers with external side
effects should be idempotent because a worker lease can expire and cause a step to retry.
Execution requests require `workflows:execute` or `agents:execute`; execution inspection
and controls use `executions:read`, `executions:write`, and `executions:approve` API-key
scopes respectively.

Uploads use `POST /api/v1/storage` with multipart `file`, `category` (`datasets`,
`artifacts`, `logs`, or `generated`), and optional `project_id` fields. File metadata is
owner-scoped unless attached to a project, where project members can read it. List with
`GET /api/v1/storage`, download with `GET /api/v1/storage/{object_id}/download`, and delete
with `DELETE /api/v1/storage/{object_id}`. These routes require `storage:read` or
`storage:write` API-key scopes. Execution artifacts and event logs are also copied to
object storage while their searchable metadata and durable execution state remain in SQL.

## AI and model governance

The authenticated `/api/v1/model-governance` API stores owner-scoped provider
configurations, immutable model and prompt versions, and model routes. Provider credentials
are encrypted at rest using `CREDENTIAL_ENCRYPTION_KEY`; supply a unique secret through the
deployment secret manager, and keep it stable to decrypt existing credentials. Rotate a
provider credential with `PUT /providers/{provider_id}/credential`. Provider APIs return
only a credential hint and configured flag.

Configure generation routing with `POST /providers`, `POST /models`, and `POST /routes`;
generate through `POST /generate` or run exact-match/contains evaluations through
`POST /evaluations`. The OpenAI-compatible adapter uses HTTPS and a 30-second request
timeout. A deterministic `mock` adapter is available only outside production. Invocations
record provider/model and prompt versions, status, latency, usage, estimated cost, quality
scores, and guardrail decisions, but do not persist prompt or response text. Configure
per-owner PII redaction/blocking, moderation terms, and size limits at `PUT /policy`.
Requests use `models:read`, `models:write`, `models:execute`, and `models:evaluate` API-key
scopes as appropriate.

## Enterprise security

Browser sign-in supports Microsoft Entra OIDC at `/api/v1/auth/entra/login`; configure
the Entra tenant, client credentials, exact callback URI, and success redirect with
environment variables. Link each local tenant to its Entra directory by setting the
tenant's `external_id` to the Entra `tid`. SSO does not auto-provision users: users must
already belong to the linked tenant. Password users can enroll or disable email OTP MFA
through `/api/v1/auth/mfa/email/challenge` and `/api/v1/auth/mfa/email/verify`; configure
SMTP with STARTTLS before enabling MFA.

The browser uses HttpOnly access/refresh cookies and a double-submit CSRF token. Sessions
are tenant-bound, refresh tokens rotate, and `/api/v1/auth/sessions` supports session
inspection and revocation. Password login remains compatible with bearer-token API
clients. Multi-tenant users select a workspace at login or switch via the UI.

All authenticated SQL mutations are recorded in the tenant audit stream. Tenant
owners/admins can read it at `/api/v1/audit-logs/security`. API keys and provider/webhook
secrets are never included in audit details. Webhook URLs must use HTTPS and a hostname
explicitly listed in `WEBHOOK_ALLOWED_HOSTS`; events include an HMAC-SHA256 signature
over `<timestamp>.<raw-body>` in `X-JKAIVerse-Signature`, plus event ID and timestamp
headers. Consumers should compare signatures in constant time and reject stale timestamps.

For encryption-key rotation, set the new `CREDENTIAL_ENCRYPTION_KEY` and temporarily
provide the old key in `CREDENTIAL_ENCRYPTION_PREVIOUS_KEYS`, then call
`POST /api/v1/model-governance/credentials/rotate-encryption-key` as a tenant owner/admin.
After the call succeeds, remove the old key from the previous-key list. The operation
rewraps provider and webhook secrets without returning their plaintext.

## Deployment

Build the container images from the repository root with
`docker build -f backend/Dockerfile backend` and
`docker build -f frontend/Dockerfile frontend`. Production Kubernetes templates are in
[infrastructure/helm/jkaiverse](infrastructure/helm/jkaiverse). The chart expects a
pre-created Secret (default name `jkaiverse-runtime`) with `DATABASE_URL`, `JWT_SECRET`,
`SESSION_SECRET`, `API_KEY_PEPPER`, `CREDENTIAL_ENCRYPTION_KEY`, `REDIS_URL`,
`RABBITMQ_URL`, `OBJECT_STORAGE_ACCESS_KEY`, and `OBJECT_STORAGE_SECRET_KEY`. Configure
SMTP and Entra credentials there when enabling email MFA and OIDC. `WEBHOOK_ALLOWED_HOSTS`
must contain only approved outbound webhook hosts. It deploys API and worker
separately, runs Alembic as a Helm pre-install/pre-upgrade Job, and uses externally
managed PostgreSQL, Redis, RabbitMQ, and S3-compatible object storage.

Set image repositories/tags, ingress host/TLS, CORS origins, external object-storage
endpoint, and secret name for the target environment before installing. Do not put
production credentials in chart values.

On pushes to `main`, successful CI deploys to the GitHub `staging` environment. A
successful push of a `v*` tag deploys the same tested commit to `production`; configure
required reviewers on that GitHub environment to gate production releases. Both
environments need a `KUBE_CONFIG` secret and `KUBE_NAMESPACE`, `INGRESS_HOST`, and
`INGRESS_TLS_SECRET` and `IMAGE_PULL_SECRET` variables. `RUNTIME_SECRET_NAME`
defaults to `jkaiverse-runtime`; `OTLP_ENDPOINT` is optional. Create the runtime
Kubernetes Secret and GHCR image-pull secret before deployment; the pipelines never
put application credentials in Helm values.
