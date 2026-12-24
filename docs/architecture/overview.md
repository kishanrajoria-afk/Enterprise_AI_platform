# Architecture overview

## System context

JKAIVerse is a multi-tenant AI platform with a React workspace UI and a FastAPI API.
Persistent application state is stored in PostgreSQL in Compose/production and can use
SQLite for local direct-host development. Long-running workflow and agent executions are
durable SQL records processed by a worker. Optional object storage holds uploaded files
and execution artifacts.

```mermaid
flowchart LR
  Browser[Browser] -->|Vite dev proxy or ingress| Frontend[React + Vite]
  Frontend -->|/api/v1, cookies or bearer| API[FastAPI API]
  API --> DB[(PostgreSQL / SQLite)]
  API --> Redis[(Redis cache / rate limit)]
  API --> Broker[(RabbitMQ wake-ups)]
  API --> S3[(S3-compatible object storage)]
  API -->|OTLP spans| Tempo[Tempo]
  API -->|/metrics| Prom[Prometheus]
  Worker[Execution worker] --> DB
  Worker --> Broker
  Worker --> S3
  Worker -->|OTLP spans| Tempo
  Worker -->|/metrics| Prom
  API -->|JSON stdout| Logs[Container logs]
  Worker -->|JSON stdout| Logs
  Logs --> Promtail[Promtail] --> Loki[Loki]
  Grafana[Grafana] --> Prom
  Grafana --> Loki
  Grafana --> Tempo
```

## Runtime components

| Component | Responsibility |
| --- | --- |
| `frontend/` | React 19 UI, React Query data fetching, Vite development server/build, route/workspace navigation and browser-local favorites/recent items. |
| `backend/app/main.py` | FastAPI app, middleware, versioned router, lifecycle/database initialization, optional embedded worker, `/metrics`, request metrics and trace instrumentation. |
| `backend/app/api/router.py` | Composes health and feature routers under `/api/v1`. |
| `backend/app/features/` | Feature-oriented API routes, schemas, services, repositories, and domain behavior. |
| `backend/app/core/` | Settings, authentication/authorization, audit, request context, cache/broker/object-storage adapters, and observability. |
| `backend/app/db/` + `backend/alembic/` | SQLAlchemy models, compatibility access, and versioned schema migrations. |
| `backend/app/worker.py` | Separate execution worker process with optional RabbitMQ wake-up consumption, SQL polling recovery, and a Prometheus metrics listener. |
| `frontend/Dockerfile`, `backend/Dockerfile` | Production images; Compose mounts source and uses development commands for local iteration. |
| `infrastructure/helm/jkaiverse/` | Kubernetes API, worker, frontend, configuration, migration Job, and ingress templates. |

Feature routes generally follow a route → service → repository → database/object-store
boundary. Some feature modules share generic domain-resource CRUD infrastructure; inspect
the corresponding module before extending it.

## Request and identity flow

1. The browser requests the frontend. Vite proxies `/api` to the backend in development;
   the ingress routes frontend and API traffic in deployments.
2. Authentication accepts an access cookie, bearer access token, or API key. Browser
   unsafe methods require the CSRF cookie/header pair.
3. The backend resolves the identity and active tenant, then feature dependencies enforce
   tenant role, project membership, and—when using an API key—scopes.
4. Services coordinate use cases; repositories persist ownership and tenant-bound data.
   Mutations are written to the security audit stream.
5. The response includes correlation headers when request context middleware supplies
   them; structured logs carry request/execution IDs and active trace/span IDs.

Frontend API calls default to `/api/v1`; local Vite proxy target defaults to
`http://127.0.0.1:8000`. Configure through `VITE_API_BASE_URL` and
`VITE_API_PROXY_TARGET`.

## Workflow and agent execution flow

1. A workflow definition is published as an immutable version. An agent has a runtime
   configuration that selects allowlisted tools and resource budgets.
2. An execution request is validated and persisted in SQL with schedule, retries,
   idempotency metadata, and a trace ID. The API attempts to publish a RabbitMQ wake-up.
3. The separate worker consumes wake-ups and polls the SQL execution store as a recovery
   mechanism. Execution leases prevent concurrent claims; lease recovery can cause a
   step to run again, so external side effects must be idempotent.
4. Execution status, steps, events/logs, traces, and artifacts remain inspectable through
   execution endpoints. Artifacts may additionally be copied to object storage.
5. OpenTelemetry trace context is propagated to worker execution spans. Workflow/model
   counters and durations are exported to Prometheus.

The API can run an embedded polling worker when `WORKER_ENABLED=true` (the development
default). Compose and production separate API and worker processes; production API
instances should set `WORKER_ENABLED=false`.

## Data and ownership boundaries

- PostgreSQL is the production system of record for users, tenants, memberships, projects,
  domain resources, auth sessions, API keys, audit records, workflow definitions, and
  execution state.
- SQLite is supported as a local development database. Production configuration rejects
  non-PostgreSQL `DATABASE_URL`.
- Object bytes live in S3-compatible storage; SQL stores owner/project/category/key,
  content metadata, size, and checksum. Storage is optional for API startup, but storage
  endpoints return `503` unless enabled and configured.
- Redis is an optional cache/rate-limit backend in development; production requires
  `REDIS_URL`.
- RabbitMQ carries execution wake-up messages, not the durable execution record. The SQL
  polling recovery path remains active.
- Browser favorites and recent resources are stored in browser local storage and are not
  synchronized server-side.

## Security boundaries

- Tenant resolution is applied to authenticated requests; API keys are bound to a tenant.
- Project routes apply project membership roles separately from tenant roles.
- API-key permissions use explicit scopes (see [API reference](../api/README.md)).
- Browser session cookies are HttpOnly; state-changing cookie-authenticated requests
  require CSRF validation.
- Production requires non-development JWT, session, API-key pepper, and credential
  encryption secrets; external service URLs and secrets are environment-provided.
- Provider credentials and webhook signing secrets are encrypted at rest. Credential
  rotation rewraps encrypted secrets; old keys may be supplied temporarily during
  rotation.
- Webhook egress is limited to HTTPS hostnames in `WEBHOOK_ALLOWED_HOSTS`.
- Workflow tool execution is allowlisted; workflow definitions cannot run arbitrary code.

## Observability and probes

- JSON logs go to stdout. Fields include UTC timestamp, level, logger, message, service,
  and when available request ID, execution ID, trace ID, span ID, and exception.
- HTTP request totals and latency are recorded by method, route template, and status
  (request count) or method/route (latency); `/metrics` is excluded from HTTP metrics.
- Workflow execution and model-call totals/durations are also exported.
- OTLP export is enabled when `OTEL_EXPORTER_OTLP_ENDPOINT` is configured.
- Compose includes Prometheus, Loki/Promtail, Tempo, and a provisioned Grafana dashboard.
- Liveness only checks process responsiveness. Startup reports initialization completion.
  Readiness checks startup and database connectivity; it does not assert every optional
  integration is healthy.

## Deployment shape

The Helm chart deploys frontend, API, worker, and a migration Job. Production dependencies
(PostgreSQL, Redis, RabbitMQ, S3-compatible storage, ingress/TLS, secrets, and optionally
OTLP collector) are externally managed. CI builds immutable GHCR images, deploys main to
the configured `staging` GitHub environment, and deploys a tested `v*` tag to
`production`. Configure GitHub environment protection and deployment variables before
enabling production release.
