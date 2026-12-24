# Phase 6 — Enterprise Scalability, CI Hardening & Production Deployment

## Goal
Close every operational, CI/CD, security, and Kubernetes scalability gap so JKAIVerse satisfies all production readiness criteria in [`docs/architecture/requirements.md`](../architecture/requirements.md) and [`docs/development/testing.md`](../development/testing.md).

This phase incorporates deployment guardrails from:
- **`zaarvy` MCP guardrails** (`verify_diff_guard`, `get_task_guardrails` scope-locking, zero secret leakage).
- **`env-auditor` protocol** (strict cross-checking of `backend/app/core/config.py`, `frontend/.env.example`, `.env.example`, and Helm Secrets).
- **`ml-ops-engineer` production standards** (readiness/liveness isolation, HPA autoscaling, P95/P99 latency & error-rate alerts, safe rollback & backup/restore validation).

---

## Proposed Changes

### 1. CI & Supply-Chain Hardening (`.github/workflows/ci.yml`, `backend/pyproject.toml`)
- **Full Static Analysis Coverage**:
  - Expand `ruff format --check`, `ruff check`, and `mypy` from `app/core/observability.py` to **all of `backend/app/` and `backend/tests/`**.
  - Enforce full `frontend` ESLint, Prettier, and `tsc --noEmit` across all `src/` and `e2e/` files.
- **Security & Dependency Gates**:
  - Backend: `pip-audit` against `requirements.txt`.
  - Frontend: `npm audit --audit-level=high` + pinned `package-lock.json` (`npm ci`).
  - Container images: Trivy vulnerability scan (`CRITICAL`/`HIGH` fail-gate) before pushing release tags to GHCR.

### 2. Environment Parity & Secret Audit (`env-auditor` Compliance)
- Run automated CI check comparing every field in [`backend/app/core/config.py`](../../backend/app/core/config.py) and `import.meta.env.*` in `frontend/src/` against:
  - [`backend/.env.example`](../../backend/.env.example)
  - [`backend/.env.production.example`](../../backend/.env.production.example)
  - [`frontend/.env.example`](../../frontend/.env.example)
  - [`infrastructure/helm/jkaiverse/templates/configmap.yaml`](../../infrastructure/helm/jkaiverse/templates/configmap.yaml)
- Ensure:
  - Zero secret values (`*_SECRET`, `*_KEY`, `*_PASSWORD`, `*_URL` with credentials) carry `VITE_*` prefixes.
  - All new Phase 2–5 backend flags (`LLM_GATEWAY_BACKEND`, `VECTOR_STORE_BACKEND`, `GUARDRAIL_BACKEND`, `TOOL_SANDBOX_BACKEND`, `TOOL_ALLOWED_HOSTS`, `WORKER_DRAIN_SECONDS`) are documented with safe placeholder defaults.

### 3. Kubernetes & Helm Production Hardening (`infrastructure/helm/jkaiverse/`)
- **[NEW] `templates/hpa.yaml`**:
  - `HorizontalPodAutoscaler` (`autoscaling/v2`) for `backend` (CPU/Memory utilization) and `worker` (CPU/Memory or Prometheus queue-depth external metric).
- **[NEW] `templates/pdb.yaml`**:
  - `PodDisruptionBudget` (`minAvailable: 1`) on `backend`, `worker`, and `frontend` for zero-downtime node drains.
- **[NEW] `templates/networkpolicy.yaml`**:
  - Default-deny ingress; allow Ingress controller → `frontend`/`backend`; allow only `backend`/`worker` → PostgreSQL, Redis, RabbitMQ, S3, and approved `WEBHOOK_ALLOWED_HOSTS`/`TOOL_ALLOWED_HOSTS` egress.
- **[NEW] `templates/servicemonitor.yaml`**:
  - Prometheus `ServiceMonitor` scraping `backend` (`/metrics`) and `worker` (`:8001/metrics`) + `PrometheusRule` alerts:
    - API 5xx error rate > 1% for 5m
    - Execution queue age / due-job backlog > threshold
    - Model provider error rate spike or P99 latency degradation
    - Worker lease recovery / stalled job rate
- **[MODIFY] `templates/backend.yaml`, `templates/worker.yaml`, `templates/frontend.yaml`**:
  - Enforce container `securityContext`: `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true` (with emptyDir `/tmp`), `capabilities.drop: ["ALL"]`.
  - Add `terminationGracePeriodSeconds: 60` and `lifecycle.preStop` sleep (`5s`) on `backend` so endpoints drain before pod termination.
  - Separate `startupProbe` (`/api/v1/health/startup`), `readinessProbe` (`/api/v1/health/ready`), and `livenessProbe` (`/api/v1/health/live`).

### 4. Operational Dependencies & Local Enterprise Smoke Parity
- **Admin Dependency Diagnostics**:
  - Add `GET /api/v1/health/dependencies` (tenant admin/owner authenticated, never public) reporting status & latency of PostgreSQL, Redis, RabbitMQ, SeaweedFS/S3, and active worker heartbeat count.
- **Local Staging-Parity Compose Profile**:
  - Add an optional `docker compose --profile auth-test` service (Mailpit for Email OTP MFA testing) so MFA flows can be tested end-to-end without external SMTP credentials.

---

## Release & Rollout Acceptance Checklist
Before tagging any `v*` production release (per `.github/workflows/deploy-release.yml`):
1. `ci.yml` passes: full `ruff`, `mypy`, `pytest` (SQLite + PostgreSQL), `test-postgres-backup-restore.sh`, `vitest`, `playwright` + `axe-core`, `pip-audit`, `npm audit`, and Trivy image scan.
2. `helm lint infrastructure/helm/jkaiverse` and `helm template` pass with zero warnings; production `jkaiverse-runtime` Secret contains non-development `JWT_SECRET`, `SESSION_SECRET`, `API_KEY_PEPPER`, `CREDENTIAL_ENCRYPTION_KEY`, and managed DB/Redis/RabbitMQ/S3 credentials.
3. Alembic pre-install/pre-upgrade Job (`templates/migration.yaml`) completes cleanly before new pods become Ready.
4. Grafana overview dashboard confirms HTTP metrics, OTLP traces in Tempo, and structured JSON logs in Loki correlate via `X-Request-ID` / `X-Trace-ID`.
5. Rollback drill verified (`helm rollback` + DB backup restore tested on isolated target).
