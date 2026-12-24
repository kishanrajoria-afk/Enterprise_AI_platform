# Phase 2 — Real-Time Execution Streaming & Pluggable Agent/Workflow Tools

## Goal
Upgrade the durable workflow and agent execution runtime ([`backend/app/features/executions/`](../../backend/app/features/executions/) and [`backend/app/worker.py`](../../backend/app/worker.py)) from basic built-in test tools (`echo`, `set_value`, `wait`, `fail`, `approval`) and polling-based UI updates to **real-time SSE execution streaming**, **production AI/enterprise tools**, and **graceful worker lifecycle management**.

---

## Swappable Design Boundaries

```python
# backend/app/features/executions/ports.py
from typing import Any, Protocol


class ExecutionEventBusPort(Protocol):
    def publish(self, tenant_id: str, execution_id: str, event: dict[str, Any]) -> None: ...
    async def subscribe(self, tenant_id: str, execution_id: str): ...


class ToolHandlerPort(Protocol):
    name: str
    is_idempotent: bool
    def execute(self, tool_input: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]: ...


class ToolSandboxPort(Protocol):
    def run_tool(
        self,
        handler: ToolHandlerPort,
        tool_input: dict[str, Any],
        context: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]: ...
```

- **Event Bus**: Starts with `RedisPubSubEventBus` (with SQL polling fallback when `REDIS_URL` is unset in local dev); swappable to RabbitMQ/NATS streams without modifying execution logic.
- **Tool Sandbox**: Starts with `InProcessAllowlistSandbox` (strictly allowlisted Python handlers, no `eval`/`exec`); swappable later to `ContainerSandbox` or an OpenShell-style isolated runner via `TOOL_SANDBOX_BACKEND`.

---

## Proposed Changes

### 1. Real-Time Execution SSE Streaming
- **Event Bus Adapter** (`backend/app/core/event_bus.py`):
  - Publish structured events (`execution.started`, `step.started`, `step.completed`, `step.failed`, `approval.requested`, `execution.completed`, `execution.cancelled`) to Redis channel `exec:{tenant_id}:{execution_id}`.
- **Streaming Route** (`backend/app/features/executions/routes.py`):
  - `GET /api/v1/executions/{execution_id}/stream` (scope: `executions:read`, verifies tenant + project/owner access).
  - Returns `text/event-stream` (`StreamingResponse`), sends initial snapshot from SQL, streams live events, emits `: keepalive` every 15s, and closes cleanly on terminal state (`completed`, `failed`, `cancelled`).
  - Falls back to bounded SQL polling (every 1s) when Redis is not configured.

### 2. Production Server-Side Tools (`backend/app/features/executions/tools/`)
Keep tools strictly allowlisted and server-registered (preserving the security boundary in [`docs/architecture/overview.md`](../architecture/overview.md)):
- **`llm_generate`**: Calls `LLMGatewayPort` (Phase 4) with route/prompt/input, enforces agent token & cost budgets, and links `invocation_id` to the execution step.
- **`kb_retrieve`**: Queries `VectorStorePort` (Phase 3) scoped to the caller's tenant/project, returning grounded text chunks + citations.
- **`http_request`**: Outbound HTTPS-only tool with:
  - Explicit host allowlist (`TOOL_ALLOWED_HOSTS` / `WEBHOOK_ALLOWED_HOSTS`).
  - DNS resolution check blocking private/loopback/link-local IP ranges (`10.0.0.0/8`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.168.0.0/16`, `::1`, `fc00::/7`) to prevent SSRF.
  - Configurable timeout (default 15s) and response size cap.
- **`mcp_tool`**: Invokes an approved tool from `mcp-registry` (Phase 5) using gateway-managed encrypted credentials.
- Keep existing built-ins (`echo`, `set_value`, `wait`, `fail`, `approval`) intact for backwards compatibility and deterministic tests.

### 3. Worker Reliability, Lease Heartbeats & Graceful Drain (`backend/app/worker.py`)
- **Lease Heartbeat**: Background thread/timer renews `lease_expires_at` while long-running steps (`llm_generate`, `http_request`, batch evals) execute, preventing premature duplicate claims.
- **Graceful Shutdown (`SIGTERM` / `SIGINT`)**:
  - Stop claiming new executions immediately.
  - Wait up to `WORKER_DRAIN_SECONDS` (default `30s`) for active step completion, or release lease cleanly if interrupted.
  - Flush OpenTelemetry spans before exit.
- **Webhook Notifications**: Emit signed `X-JKAIVerse-Signature` webhook events on `execution.approval_required`, `execution.completed`, and `execution.failed`.

---

## Verification Plan
- **Unit Tests**:
  - SSRF protection tests for `http_request` (reject `http://`, localhost, `169.254.169.254`, unallowlisted domains).
  - Sandbox timeout and allowlist enforcement tests.
- **Integration Tests**:
  - End-to-end execution of a multi-step workflow (`set_value` → `approval` → `echo`) verifying SSE event order, resume after approval, and tenant isolation on `/executions/{id}/stream`.
  - Worker lease recovery simulation when a worker terminates mid-step.
- **Commands**:
  ```powershell
  Set-Location backend
  python -m pytest tests/unit tests/integration/test_execution_runtime.py -q
  ```
