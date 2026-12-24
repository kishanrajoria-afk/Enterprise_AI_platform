# Testing and delivery

## Test layers

### Backend

Tests live under `backend/tests/`:

- `unit/` — focused service, repository, and object-storage adapter behavior.
- `integration/` — API/database behavior, execution runtime, security, model governance,
  domain separation, health, and storage.
- `contracts/` — OpenAPI shape/response contract checks.
- `conftest.py` — shared fixtures and test setup.

Run all backend tests:

```powershell
Set-Location 'D:\projects\ai_plateform\code\backend'
python -m pytest -q
```

The CI workflow also runs the backend suite against PostgreSQL. Local unit/integration
tests can use the configured test database fixtures; run PostgreSQL-specific checks only
when a PostgreSQL service is available.

### Frontend

- Component tests use Vitest, Testing Library, and jsdom in `frontend/src/test/`.
- Browser E2E tests use Playwright under `frontend/e2e/`.
- `axe-core` is used for accessibility checks in UI tests/E2E flows.

```powershell
Set-Location 'D:\projects\ai_plateform\code\frontend'
npm ci
npm test
npm run test:e2e
```

The Playwright configuration starts Vite on port `4173`; install Chromium before the first
E2E run:

```powershell
npx playwright install chromium
```

On CI, the workflow uses `npx playwright install --with-deps chromium`.

## Quality checks

From the repository root, available Make targets include:

```powershell
make backend-test
make backend-lint
make backend-format-check
make backend-typecheck
make frontend-test
make frontend-build
make frontend-e2e
```

The `Makefile` uses `npm.cmd` for Windows compatibility. If GNU Make is not installed on
Windows, run the underlying commands from the relevant directories:

```powershell
Set-Location 'D:\projects\ai_plateform\code\frontend'
npm ci
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
npm run test:e2e
```

Backend CI currently checks Ruff formatting/lint and mypy for
`app/core/observability.py`, unit tests, and contract tests, then compiles and runs the
backend tests. It also builds the backend image. Expand the configured selectors when
adding new lint/typecheck coverage; do not assume every file is currently covered by
those narrow checks.

## Continuous integration

`.github/workflows/ci.yml` runs on pushes and pull requests:

1. Backend dependency install, selected Ruff format/lint and mypy checks, compileall,
   pytest, and Docker image build.
2. PostgreSQL service tests and PostgreSQL backup/restore round trip.
3. Frontend install, Prettier, ESLint, TypeScript typecheck, unit/component tests, Vite
   production build, Playwright/axe E2E, and Docker image build.

The exact workflow file is authoritative. Validate workflow changes against GitHub Actions
syntax and the repository's configured secrets/variables.

## Database backup and restore checks

Scripts use PostgreSQL's standard `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and
`PGDATABASE` variables. Do not place production passwords directly in command history.

```bash
bash scripts/postgres-backup.sh /secure/path/jkaiverse.dump
RESTORE_TARGET_DATABASE=jkaiverse_restore \
  bash scripts/postgres-restore.sh /secure/path/jkaiverse.dump
PGDATABASE=jkaiverse bash scripts/test-postgres-backup-restore.sh
```

Restore requires an existing empty target database and refuses to use the configured
source database as its target. The test script exercises a temporary restore path; inspect
its implementation before using it with production data. Protect dump files, store them
outside the repository, and periodically test restoration with an isolated database.

## Deployment pipeline

- A successful push to `main` triggers the staging deployment after all CI jobs succeed.
- A successful push of a `v*` tag triggers production deployment of the tested commit.
- The reusable workflow builds immutable backend/frontend images and deploys the Helm
  release into the named GitHub environment.
- Configure GitHub environment protection, `KUBE_CONFIG`, namespace, ingress/TLS, image
  pull secret, and the runtime Kubernetes Secret before deployment.
- The runtime Secret must contain required application secrets and dependency URLs.
  Optional OTLP export is set through `OTLP_ENDPOINT`.
- Production requires externally managed PostgreSQL, Redis, RabbitMQ, and S3-compatible
  storage. The chart deploys the application components, not these managed dependencies.

Check the full variable/secret list in [README deployment guidance](../../README.md#deployment)
and in `.github/workflows/deploy-release.yml`. Do not deploy with local Compose credentials.
