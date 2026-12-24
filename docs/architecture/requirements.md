# Architecture and operational requirements

This document states the architecture's current capabilities and operational requirements.
It is not a promise that every external integration is configured in a given deployment.
The runtime settings and deployment manifests remain authoritative for environment-specific
values.

## Product and system scope

The platform provides:

- Tenant-aware accounts, authentication, sessions, API keys, and project membership.
- Projects and domain resources for agents, workflows, model configurations, data
  integration, datasets, experiments, deployments, registries, and related platform areas.
- Durable workflow and agent execution, including versioned definitions, scheduling,
  retries, cancellation/resume, approval decisions, and inspectable execution history.
- Provider/model/prompt configuration, routing, generation, evaluation, policy enforcement,
  and invocation metadata.
- Optional object upload/download, webhooks, notifications, audit records, and observability.

The frontend includes interactive/sample content in some modules. A demo chart or
placeholder module should not be represented as operational backend telemetry unless it
is explicitly connected to the corresponding API/service.

## Current architectural constraints

| Area | Current behavior / constraint |
| --- | --- |
| API | FastAPI, versioned under `/api/v1`, with generated OpenAPI docs. |
| Frontend | React + Vite SPA. API base defaults to `/api/v1`; Vite proxies `/api` to backend in development. |
| Database | PostgreSQL required for production; SQLite supported for local development and tests. Alembic manages schema migrations. |
| Execution queue | Execution state is durable in SQL. RabbitMQ is a wake-up mechanism; worker polling is the recovery path. |
| Worker | Can be embedded in API for local development; production/Compose use a separate worker process. |
| Cache/rate limiting | Redis is optional in local development and required by production settings. |
| Object storage | Optional at app startup; storage API returns `503` when not configured. Production settings require enabled S3-compatible storage. |
| Models | `openai_compatible` adapter calls configured provider; deterministic `mock` adapter is not allowed in production. Provider timeout is 30 seconds. |
| Traces | OpenTelemetry SDK/instrumentation included; exporting requires OTLP endpoint configuration. |
| Logs | Structured JSON to stdout; centralized log retention/query requires deployment of the log stack or another collector. |
| Metrics | Prometheus-compatible `/metrics` on API and separate worker metrics port. |
| Availability | Current readiness check tests startup and SQL only; it is not an end-to-end availability test of all dependencies. |

## Security requirements

### Implemented controls

- Tenant-bound authentication and membership resolution.
- Project-level membership/role checks.
- Browser HttpOnly sessions, rotating refresh tokens, and CSRF validation for cookie-based
  writes.
- Scoped API keys, hashed/peppered server-side, with expiration and revocation.
- Password hashing and optional email OTP MFA.
- Optional Microsoft Entra OIDC for existing users in linked tenants; no automatic
  provisioning.
- Encrypted provider/webhook credentials; credentials are not returned as plaintext from
  list/read endpoints.
- Audit events for authenticated SQL mutations and important auth/security actions.
- Request-size/rate controls and HTTPS/allowlist validation for webhooks.
- Allowlisted workflow tools rather than arbitrary workflow code execution.

### Required deployment practices

- Provide unique, high-entropy `JWT_SECRET`, `SESSION_SECRET`, `API_KEY_PEPPER`, and
  `CREDENTIAL_ENCRYPTION_KEY` through a secret manager. Never reuse development placeholders.
- Keep the credential encryption key stable and protected; plan/verify previous-key
  rotation before replacing it.
- Use TLS for public ingress and HTTPS provider/webhook URLs. Configure narrow CORS
  origins and explicit `WEBHOOK_ALLOWED_HOSTS`.
- Use least-privilege API keys, expire/revoke unused keys, and avoid wildcard scopes.
- Restrict database, Redis, RabbitMQ, object-storage, Prometheus, Grafana, Loki, and Tempo
  network access to trusted service networks.
- Rotate SMTP, Entra, provider, object-store, database, broker, and monitoring credentials
  through managed secrets, not repository files or Helm values.
- Validate backup confidentiality, retention, access, and restoration; test restores in an
  isolated database before relying on them.

## Reliability and operations requirements

1. **Database and migrations**
   - Production database is PostgreSQL.
   - Apply Alembic migrations as a deployment step before new application pods serve
     traffic. CI uses PostgreSQL integration checks and a backup/restore round trip.
   - Backups must be encrypted, access controlled, retained according to the operator's
     policy, and periodically restored to a separate database.
2. **Execution durability**
   - Keep PostgreSQL as the source of truth for execution state.
   - Run worker capacity separately from API capacity in production.
   - Monitor queue age, due executions, retry/failure rate, worker availability, and lease
     recovery. Side-effecting tools must be safe to retry.
3. **Object storage**
   - Provide persistent, backed-up S3-compatible storage for uploaded files/artifacts.
   - Ensure storage bucket lifecycle, encryption-at-rest, access policy, and capacity
     alerts meet the deployment's data classification requirements.
4. **Observability**
   - Scrape API and worker metrics, export traces to an OTLP collector, and collect JSON
     stdout logs centrally.
   - Preserve request/trace/execution correlation; do not make high-cardinality IDs metric
     labels.
   - Set alert thresholds and retention explicitly for each environment.
5. **Health and rollout**
   - Use startup probes to allow migrations/app initialization to complete, readiness to
     gate traffic on DB availability, and liveness only to detect an unresponsive process.
   - Confirm safe termination/drain behavior and worker lease recovery during rollouts.
6. **Delivery**
   - Build immutable frontend/backend images from a tested commit.
   - Keep staging and production configuration/secrets separate.
   - Gate production releases with GitHub environment protection/review.

## Quality attributes and acceptance checks

The repository does not define numeric service-level objectives, capacity limits, RPO/RTO,
or latency targets. Operators must set and validate these before production use.

Suggested release acceptance:

- Unit, integration, OpenAPI contract, frontend component, and browser E2E checks pass.
- PostgreSQL migration and backup/restore workflow passes against an isolated database.
- Authentication, tenant isolation, project roles, API-key scopes, CSRF, upload limits,
  webhook validation, and provider-secret handling are covered by tests or deployment
  verification.
- API, worker, migration, and frontend images are built and the deployment's health
  probes pass.
- Critical workflows, model-call errors/latency, storage failures, and database health
  have observable dashboards or alerts.
- Accessibility checks pass for tested UI flows; responsive behavior is reviewed on
  keyboard and narrow viewports.

## Supported local development modes

- **Compose:** PostgreSQL, Redis, RabbitMQ, SeaweedFS, API, worker, frontend, and local
  observability stack.
- **Direct host:** SQLite by default, backend and frontend started separately. This is
  suitable for UI/API exploration but does not provide Prometheus/Grafana, S3 storage, or
  production-equivalent dependency behavior.

See [development setup](../development/setup.md) and [testing and delivery](../development/testing.md).
