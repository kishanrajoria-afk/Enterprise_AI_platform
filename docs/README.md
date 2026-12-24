# JKAIVerse documentation

This documentation describes the current implementation in this repository. Where a
section describes a recommendation or a production target rather than shipped behavior,
it is labeled as such. The running FastAPI OpenAPI schema is the canonical source for
request/response schemas and operation details.

## Start here

- [API reference](api/README.md) — authentication, resource routes, execution APIs,
  model governance, errors, and API-key scopes.
- [Architecture overview](architecture/overview.md) — components, data ownership,
  request/execution flows, security boundaries, and observability.
- [Architecture requirements](architecture/requirements.md) — current capabilities,
  operational constraints, and production acceptance requirements.
- [Development setup](development/setup.md) — Docker and direct-host setup, configuration,
  migrations, and routine commands.
- [Testing and delivery](development/testing.md) — test layers, checks, CI, backup/restore,
  and deployment promotion.

## Sources of truth

- Interactive API docs: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Local service topology: [`../docker-compose.yml`](../docker-compose.yml)
- Helm chart: [`../infrastructure/helm/jkaiverse`](../infrastructure/helm/jkaiverse)
- CI and delivery: [`../.github/workflows`](../.github/workflows)
- Runtime settings: [`../backend/app/core/config.py`](../backend/app/core/config.py)

When endpoint schemas or configuration change, update the relevant document and verify
the behavior against the running application or source definitions.
