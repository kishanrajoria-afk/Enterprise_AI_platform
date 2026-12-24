# Phase 1 — Frontend Architecture Refactor, Cache Safety & Live API Wiring

## Goal
Replace the 5,704-line monolithic [`frontend/src/components/AIPlatformInteractiveUI.jsx`](../../frontend/src/components/AIPlatformInteractiveUI.jsx) with a modular, linted, typechecked feature architecture, enforce strict multi-tenant cache isolation in React Query, and eliminate all simulated/sample UI data by wiring every module to live `/api/v1` endpoints.

---

## Why This Comes First
- `AIPlatformInteractiveUI.jsx` is currently excluded from `eslint` and `prettier` in [`frontend/package.json`](../../frontend/package.json).
- [`frontend/src/api/queries.js`](../../frontend/src/api/queries.js) only wraps `projects` and generic `domain` CRUD—meaning `executions`, `model_governance`, `storage`, `api_keys`, `webhooks`, `audit_logs/security`, `sessions`, and `mfa` are not exposed cleanly.
- Query keys are currently `["projects"]` and `["domain", domain]` without `tenantId`, risking stale cross-tenant cache hits on `/auth/switch-tenant` or logout.
- [`note.txt`](../../note.txt) and [`docs/architecture/requirements.md`](../architecture/requirements.md) explicitly flag simulated homepage charts and secondary modules that must connect to live telemetry.

---

## Swappable Design Boundary (Data Fetching Facade)

Keep UI components decoupled from `@tanstack/react-query` so it can be replaced with `swr` or an internal fetch layer later without touching feature views:

```text
UI Feature Components (src/features/*)
   │  import hooks only from src/api/hooks/
   ▼
Data Hook Facade (src/api/hooks/*.js)
   │  handles caching, invalidation, tenant scoping
   ▼
Typed HTTP Client Modules (src/api/services/*.js)
   │  fetch + CSRF + 401 refresh + error normalization (ApiError)
   ▼
FastAPI Backend (/api/v1)
```

---

## Proposed File Changes

### 1. Typed Service Modules (`frontend/src/api/services/`)
Split [`frontend/src/api/client.js`](../../frontend/src/api/client.js) into domain-focused service modules (keeping `client.js` as a re-export barrel during migration):
- `http.js` — `apiRequest`, CSRF cookie extraction, 401 refresh retry, `ApiError`.
- `auth.js` — login, register, MFA (`loginMfa`, `entraMfa`, `mfaChallenge`, `mfaVerify`), sessions (`listSessions`, `revokeSession`), `switchTenant`, `tenants`.
- `projects.js` — project CRUD + member add/update/remove.
- `executions.js` — workflow versions, agent runtime/memory, enqueue workflow/agent execution, steps/logs/traces/artifacts, cancel/resume/approval, SSE stream helper.
- `modelGovernance.js` — providers, credential rotation, models, prompts, routes, policy, generate, invocations, evaluations, analytics, encryption key rotation.
- `storage.js` — multipart upload (`FormData`, respecting `25 MiB` cap), list, download URL, delete.
- `security.js` — API keys (one-time copy), webhooks + secret rotation, tenant members, `/audit-logs/security`.

### 2. Tenant-Scoped Hook Facade (`frontend/src/api/hooks/`)
- **Mandatory Query Key Convention**: Every query key MUST begin with `[tenantId, ...]` (e.g., `[tenantId, "projects"]`, `[tenantId, "executions", filters]`).
- **Session & Tenant Cache Hygiene** (`frontend/src/main.jsx` + auth context):
  - Call `queryClient.clear()` immediately on `logout`, `401` refresh failure, and `switchTenant` success so zero tenant data persists in memory.
  - Disable `gcTime` persistence to `localStorage` for authenticated payloads (only favorites/recent route IDs live in browser storage, per [`docs/architecture/overview.md`](../architecture/overview.md)).

### 3. Modular Feature Views (`frontend/src/features/`)
Break `AIPlatformInteractiveUI.jsx` into focused feature folders while preserving [`AppNavigation.jsx`](../../frontend/src/components/AppNavigation.jsx) (`Ctrl+K` command palette, favorites/recent, mobile drawer, sign-out confirmation):
- `src/features/auth/` — Sign-in, Register, Email OTP MFA modal, Tenant selector, Entra SSO button.
- `src/features/dashboard/` — Live KPIs & charts fed by `/executions` and `/model-governance/analytics` (Phase 4) with clean empty states when no data exists (no hardcoded sample arrays).
- `src/features/projects/` — Project workspace + role/member management.
- `src/features/studio/` — Model playground (`/model-governance/generate`), prompt version tester, and evaluation runner.
- `src/features/workflows/` — Versioned workflow builder (allowlisted tools), execution launcher, step/log/trace/artifact inspector, and live status stream.
- `src/features/agents/` — Agent runtime editor (tools, memory, guardrails, budgets), memory viewer, and human-in-the-loop approval queue.
- `src/features/governance/` — Providers, encrypted credential entry, models, routes, PII/moderation policy.
- `src/features/knowledge/` — Knowledge base list, file upload (`/storage`), and query playground.
- `src/features/security/` — API keys, active sessions revocation, MFA toggle, webhooks, tenant members, and security audit log viewer.

### 4. Quality Gates (`frontend/package.json`)
- Expand `lint` and `format:check` scripts to include all files under `src/` and `e2e/`.
- Add JSDoc / TypeScript strict checks (`tsc --noEmit`) across all new `src/api/**` and `src/features/**` modules.

---

## Verification Plan
- **Unit / Component Tests (`Vitest` + Testing Library)**:
  - Verify `queryClient.clear()` executes on tenant switch and logout.
  - Verify CSRF header attachment on unsafe requests and 401 refresh retry behavior.
  - Verify empty-state rendering on dashboard when `/executions` returns `[]` (confirming zero simulated metrics).
- **E2E & Accessibility (`Playwright` + `axe-core`)**:
  - Update [`frontend/e2e/authentication.spec.js`](../../frontend/e2e/authentication.spec.js) and add smoke specs for Projects, Workflows, Agents, and Governance with `axe-core` WCAG checks on desktop + mobile viewports.
- **Commands**:
  ```powershell
  Set-Location frontend
  npm run format:check
  npm run lint
  npm run typecheck
  npm test
  npm run build
  npm run test:e2e
  ```
