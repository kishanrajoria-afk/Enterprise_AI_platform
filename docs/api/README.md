# API reference

## Base URL and schema

All application API routes are versioned under `/api/v1`. For local development:

- API base: `http://localhost:8000/api/v1`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

The tables below are a navigation aid. FastAPI's generated OpenAPI document is
authoritative for exact schemas, optional fields, status codes, and validation rules.
The Prometheus scrape endpoint `/metrics` is intentionally outside the versioned API.

## Authentication

The API accepts these credential forms:

1. **Browser session cookies.** The UI signs in using HttpOnly access and refresh cookies.
   The browser also receives a readable `csrf_token` cookie. Unsafe requests made with
   cookie authentication must send the same value in `X-CSRF-Token`. An `Origin` header,
   when present, must match configured `CORS_ORIGINS`.
2. **Bearer access token.** `POST /auth/login` returns an access token unless the request
   has `X-Session-Mode: cookie`. Send bearer tokens as
   `Authorization: Bearer <access_token>`.
3. **API key.** Send the key as `X-API-Key: <key>`. The server also recognizes a `jka_`
   key in an `Authorization: Bearer ...` or `Authorization: Api-Key ...` header.
   API keys are tenant-bound and scope-limited. The complete key value is returned only
   when created; save it securely at that time.

`X-Tenant-ID` can select an accessible tenant. A credential bound to a tenant cannot
use this header to switch to a different tenant. Browser tenant switching is handled
through `/auth/switch-tenant`.

### Common authentication and authorization outcomes

| HTTP status | Meaning |
| --- | --- |
| `401` | Missing, invalid, expired, revoked, or inactive credential/session. |
| `403` | Authenticated but not authorized; may also indicate missing CSRF token, a
  disallowed origin, tenant mismatch, project role restriction, or missing API-key scope. |
| `404` | Resource not found or intentionally hidden from the caller's scope. |
| `409` | State conflict, such as a duplicate account or conflicting resource state. |
| `413` | Request or uploaded file exceeds the configured size limit. |
| `422` | Request validation failed. FastAPI returns a structured `detail` validation list. |
| `429` | Request rate limit exceeded. |
| `503` | A required service or optional capability, such as object storage or OIDC, is unavailable. |

Most errors use FastAPI's JSON shape:

```json
{"detail": "Description of the error"}
```

For browser-cookie writes, a missing or invalid CSRF token returns `403`. Never put API
keys, passwords, model-provider credentials, or refresh tokens in URLs or logs.

## Health and metrics

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Basic service and environment information. |
| `GET` | `/health/live` | Liveness: process responds. Does not test dependencies. |
| `GET` | `/health/ready` | Readiness: startup is complete and database answers `SELECT 1`. |
| `GET` | `/health/startup` | Startup probe: returns `503` until startup initialization completes. |
| `GET` | `/metrics` | Prometheus metrics; not included in OpenAPI. |

Health routes are unauthenticated. The API's `/metrics` route returns `404` when
`METRICS_ENABLED=false`. The worker exposes its metrics server on `METRICS_PORT`
(default `8001`).

## Authentication routes

Prefix: `/auth`.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/register` | Create a local user. Password length is 8–128 characters; first user receives the initial admin role. |
| `POST` | `/login` | Authenticate. Can request cookie mode with `X-Session-Mode: cookie`; may return a tenant-selection or MFA challenge response. |
| `POST` | `/login/mfa` | Complete a password-login email OTP challenge. |
| `POST` | `/refresh` | Rotate the browser refresh session and access cookie; requires CSRF protection. |
| `POST` | `/logout` | Revoke the current session and clear cookies. |
| `GET` | `/me` | Return the authenticated user's profile. |
| `POST` | `/switch-tenant` | Switch an authenticated browser session to another tenant membership; requires CSRF protection. |
| `GET` | `/sessions` | List the caller's sessions. |
| `DELETE` | `/sessions/{session_id}` | Revoke one of the caller's sessions. |
| `POST` | `/mfa/email/challenge` | Send a challenge to enable or disable email OTP MFA. |
| `POST` | `/mfa/email/verify` | Verify challenge and toggle MFA; requires CSRF protection. |
| `GET` | `/entra/login` | Start Microsoft Entra OIDC; returns `503` when not configured. |
| `GET` | `/entra/callback` | OIDC callback; user must already belong to a tenant linked to the Entra directory. |
| `POST` | `/entra/mfa` | Complete email OTP after Entra authentication when MFA is enabled. |

For browser login, the frontend supplies `X-Session-Mode: cookie`. Local user registration
does not establish a session by itself; the frontend signs in after registration.
Entra SSO requires the deployment's OIDC settings, a matching callback URI, a tenant
linked by external directory ID, and an existing user membership. Email OTP requires
SMTP configuration.

## Projects and project membership

Prefix: `/projects`.

| Method | Path | Required API-key scope | Description |
| --- | --- | --- | --- |
| `GET` | `/projects` | `projects:read` | List accessible projects. |
| `POST` | `/projects` | `projects:write` | Create a project. Body: `name` (required, 1–100 chars), optional `description`, `owner`, `tags`, `accent`. |
| `GET` | `/projects/{project_id}` | `projects:read` | Read a project. |
| `PATCH` | `/projects/{project_id}` | `projects:write` | Update project fields. |
| `DELETE` | `/projects/{project_id}` | `projects:write` | Delete a project; project owner only. Returns `204`. |
| `GET` | `/projects/{project_id}/members` | `projects:read` | List project members. |
| `POST` | `/projects/{project_id}/members` | `projects:admin` | Add an existing user by `user_id` or email with a project role. |
| `PATCH` | `/projects/{project_id}/members/{member_id}` | `projects:admin` | Update project member role. |
| `DELETE` | `/projects/{project_id}/members/{member_id}` | `projects:admin` | Remove a member; project owner cannot be removed. |

The role checks in addition to the API-key scopes still apply. Project roles include
`owner`, `admin`, `member`, and `viewer`. A project owner is assigned by creation and
cannot be reassigned through member-management routes.

## Domain resource APIs

The following resources share a CRUD route pattern:

| Resource | Collection path | Read scope | Write scope |
| --- | --- | --- | --- |
| Agents | `/agents` | `agents:read` | `agents:write` |
| Workflows | `/workflows` | `workflows:read` | `workflows:write` |
| LLM configurations | `/llm-configurations` | `llm:read` | `llm:write` |
| Knowledge bases | `/knowledge-bases` | `knowledge_bases:read` | `knowledge_bases:write` |
| Datasources | `/datasources` | `datasources:read` | `datasources:write` |
| Datasinks | `/datasinks` | `datasinks:read` | `datasinks:write` |
| Datasets | `/datasets` | `datasets:read` | `datasets:write` |
| Feature stores | `/feature-stores` | `feature_stores:read` | `feature_stores:write` |
| Experiments | `/experiments` | `experiments:read` | `experiments:write` |
| Models | `/models` | `models:read` | `models:write` |
| Deployments | `/deployments` | `deployments:read` | `deployments:write` |
| Servings | `/servings` | `servings:read` | `servings:write` |
| OpenAPI registry | `/openapi-registry` | `openapi:read` | `openapi:write` |
| MCP registry | `/mcp-registry` | `mcp:read` | `mcp:write` |
| Identity registry | `/identity-registry` | `identity:read` | `identity:write` |
| Function registry | `/function-registry` | `functions:read` | `functions:write` |
| Notifications | `/notifications` | `notifications:read` | `notifications:write` |
| Metrics resources | `/metrics` | `metrics:read` | `metrics:write` |

For each collection path `{path}`, the API exposes:

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `{path}` | List current user's resources. |
| `POST` | `{path}` | Create a resource; returns `201`. |
| `GET` | `{path}/{resource_id}` | Read one resource. |
| `PATCH` | `{path}/{resource_id}` | Partially update a resource. |
| `DELETE` | `{path}/{resource_id}` | Delete a resource; returns `204`. |

Domain create bodies use `{ "name": "...", "description": "", "project_id": null, "data": {} }`.
`name` is required (1–200 characters), `description` is at most 2,000 characters, and
the feature-specific payload is stored in `data`. Patch accepts any subset of these
fields. The response includes `id`, `domain`, `name`, `description`, `project_id`,
`owner_id`, `data`, `created_at`, and `updated_at`.

The audit-log resource collection is a partial exception: `GET /audit-logs`,
`POST /audit-logs`, and `GET /audit-logs/{resource_id}` are implemented, but no
generic `PATCH` or `DELETE` route is exposed. Security audit events are a separate
append-oriented stream described below.

### Audit security events

`GET /audit-logs/security?limit=100` is a separate endpoint, limited to 1–500 events.
It requires the `audit_logs:read` scope and tenant owner/admin privileges. It returns
the security audit stream for the active tenant.

## Workflow and agent executions

The execution routes are top-level under `/api/v1` (not nested under a router prefix).

| Method | Path | Required API-key scope | Purpose |
| --- | --- | --- | --- |
| `POST` | `/workflows/{workflow_id}/versions` | `workflows:write` | Publish an immutable workflow version. |
| `GET` | `/workflows/{workflow_id}/versions` | `workflows:read` | List published versions. |
| `POST` | `/workflows/{workflow_id}/executions` | `workflows:execute` | Enqueue workflow execution; returns `202`. |
| `GET` | `/workflows/{workflow_id}/executions` | `workflows:read` | List executions for a workflow. |
| `GET` | `/agents/{agent_id}/runtime` | `agents:read` | Read agent tool, memory, approval, guardrail, and budget configuration. |
| `PUT` | `/agents/{agent_id}/runtime` | `agents:write` | Replace agent runtime configuration. |
| `GET` | `/agents/{agent_id}/memory` | `agents:read` | Read up to 100 recent agent memory records. |
| `POST` | `/agents/{agent_id}/executions` | `agents:execute` | Enqueue agent execution; returns `202`. |
| `GET` | `/agents/{agent_id}/executions` | `agents:read` | List executions for an agent. |
| `GET` | `/executions` | `executions:read` | List accessible executions; optional `resource_kind=workflow|agent` and `resource_id`. |
| `GET` | `/executions/{execution_id}` | `executions:read` | Read execution status/result. |
| `GET` | `/executions/{execution_id}/steps` | `executions:read` | Read step records. |
| `GET` | `/executions/{execution_id}/logs` | `executions:read` | Read execution event records. |
| `GET` | `/executions/{execution_id}/traces` | `executions:read` | Read trace ID, step spans, and events. |
| `GET` | `/executions/{execution_id}/artifacts` | `executions:read` | Read artifact metadata. |
| `POST` | `/executions/{execution_id}/cancel` | `executions:write` | Request cancellation. |
| `POST` | `/executions/{execution_id}/resume` | `executions:write` | Resume a failed or cancelled execution. |
| `POST` | `/executions/{execution_id}/approval` | `executions:approve` | Submit an approval decision and optional comment. |

Workflow version bodies contain a `version`, `steps`, and retry settings. Each step
specifies a name, an allowlisted tool, input object, and whether to store an artifact.
Execution requests can specify input, version, scheduled time, retry overrides, and an
idempotency key (up to 128 characters). The built-in tool set is `echo`, `set_value`,
`wait`, `fail`, and `approval`. Arbitrary code is not executed from workflow definitions.

Execution records are durable in SQL. RabbitMQ is used for wake-up notifications; workers
also poll SQL so queued or scheduled work can recover if a notification is missed.
Workers claim execution leases, so custom side-effecting tools should be idempotent.

## AI and model governance

Prefix: `/model-governance`. All routes require authentication and the listed API-key
scope. Provider credentials are encrypted at rest and responses expose only a configured
flag and credential hint.

| Method | Path | Scope | Purpose |
| --- | --- | --- | --- |
| `POST` | `/providers` | `models:write` | Register `openai_compatible` or non-production `mock` provider. |
| `GET` | `/providers` | `models:read` | List providers. |
| `PUT` | `/providers/{provider_id}/credential` | `models:write` | Replace provider credential. |
| `POST` | `/models` | `models:write` | Register provider model, version, context window, and cost rates. |
| `GET` | `/models` | `models:read` | List model records. |
| `POST` | `/prompts` | `models:write` | Create a named, versioned prompt template. |
| `GET` | `/prompts` | `models:read` | List prompt versions. |
| `POST` | `/routes` | `models:write` | Create priority or lowest-cost model route with fallback setting. |
| `GET` | `/routes` | `models:read` | List model routes. |
| `GET` | `/policy` | `models:read` | Read current PII/moderation/size policy. |
| `PUT` | `/policy` | `models:write` | Replace current policy. |
| `POST` | `/generate` | `models:execute` | Generate using a route and input or prompt version. |
| `GET` | `/invocations` | `models:read` | List invocation metadata. |
| `POST` | `/evaluations` | `models:evaluate` | Run exact-match or contains-expected cases. |
| `POST` | `/credentials/rotate-encryption-key` | `models:write` plus tenant owner/admin | Re-encrypt stored provider and webhook secrets with the active key. |

The API records invocation metadata (provider/model and prompt versions, status, latency,
token counts, cost, quality/guardrail decisions). Prompt and generated response text are
not stored in invocation records.

## Tenants, API keys, storage, and webhooks

### Tenants

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/tenants` | List memberships for the authenticated user. |
| `POST` | `/tenants` | Create a tenant. |
| `GET` | `/tenants/{tenant_id}/members` | List members; active-tenant owner/admin only. |
| `POST` | `/tenants/{tenant_id}/members` | Add an existing user; active-tenant owner/admin only. |
| `DELETE` | `/tenants/{tenant_id}/members/{member_id}` | Remove member; active-tenant owner/admin only. |

### API keys

| Method | Path | Scope | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api-keys` | `api_keys:write` | Create a key. The full key is returned only in this response. |
| `GET` | `/api-keys` | `api_keys:read` | List key metadata; secret values are not returned. |
| `DELETE` | `/api-keys/{key_id}` | `api_keys:write` | Revoke a key. |

Use narrowly scoped keys and set an expiry where possible. Common scopes include
`projects:read`, `projects:write`, `projects:admin`, resource-specific `*:read`/`*:write`,
and the execution/model/storage/webhook scopes listed in the endpoint tables. The server
enforces exact scopes; `*` grants all scopes and should be restricted to controlled
administrative use.

### Object storage

Object storage must be enabled and configured; otherwise routes return `503`.

| Method | Path | Scope | Purpose |
| --- | --- | --- | --- |
| `GET` | `/storage?category=...&project_id=...` | `storage:read` | List metadata, optionally filtered. Categories: `datasets`, `artifacts`, `logs`, `generated`. |
| `POST` | `/storage` | `storage:write` | Multipart upload with required `file`, `category`, and optional `project_id`; default maximum is 25 MiB. |
| `GET` | `/storage/{object_id}/download` | `storage:read` | Download the object bytes. |
| `DELETE` | `/storage/{object_id}` | `storage:write` | Delete object and metadata. |

Object bytes are stored in the configured S3-compatible service; searchable metadata and
ownership information are stored in SQL. Uploads to a project require project membership;
viewers cannot upload.

### Webhooks

| Method | Path | Scope | Purpose |
| --- | --- | --- | --- |
| `GET` | `/webhooks` | `webhooks:read` | List webhook metadata. |
| `POST` | `/webhooks` | `webhooks:write` | Register a webhook; creation may return the signing secret. |
| `POST` | `/webhooks/{webhook_id}/rotate-secret` | `webhooks:write` plus tenant owner/admin | Rotate the signing secret. |
| `DELETE` | `/webhooks/{webhook_id}` | `webhooks:write` | Remove a webhook. |

Webhook URLs must be HTTPS and their hostname must appear in `WEBHOOK_ALLOWED_HOSTS`.
Delivered events include `X-JKAIVerse-Signature`, an HMAC-SHA256 signature over
`<timestamp>.<raw-body>`, plus event ID and timestamp headers. Receivers should compare
signatures in constant time and reject stale timestamps.

## Example: create and inspect a project

For a bearer-token client, sign in without cookie mode and use the returned `access_token`.
The exact response may include additional fields; consult `/docs`.

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","password":"replace-with-local-password"}'
```

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo project","description":"Local API walkthrough","tags":["demo"]}'
```

```bash
curl http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer <access_token>"
```

Never commit real credentials into examples, shell history, or source control. For local
browser usage, use the frontend's cookie-based sign-in rather than copying session cookies.
