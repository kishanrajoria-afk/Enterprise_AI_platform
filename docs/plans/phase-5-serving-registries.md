# Phase 5 — Model Serving, Deployments & MCP / OpenAPI Registries

## Goal
Connect the remaining domain scaffolding—[`deployments_servings/`](../../backend/app/features/deployments_servings/) and [`registries/`](../../backend/app/features/registries/) (`mcp-registry`, `openapi-registry`, `function-registry`)—to operational model-serving health/routing workflows and governed agent tool execution.

---

## Swappable Design Boundaries

```python
# backend/app/features/deployments_servings/ports.py
from typing import Any, Protocol


class ServingRuntimePort(Protocol):
    runtime_type: str  # e.g. "vllm", "ollama", "kserve", "openai_compatible", "inhouse"
    def probe_health(self, endpoint_url: str, headers: dict[str, str]) -> dict[str, Any]: ...
    def list_models(self, endpoint_url: str, headers: dict[str, str]) -> list[str]: ...
```

```python
# backend/app/features/registries/ports.py
from typing import Any, Protocol


class MCPClientPort(Protocol):
    def discover_tools(self, server_url: str, headers: dict[str, str]) -> list[dict[str, Any]]: ...
    def call_tool(
        self,
        server_url: str,
        tool_name: str,
        arguments: dict[str, Any],
        headers: dict[str, str],
        timeout_seconds: float,
    ) -> dict[str, Any]: ...
```

- **Serving Runtimes**: Supports external/cluster vLLM, Ollama, KServe, or future in-house inference servers via `ServingRuntimePort` without hardcoding Kubernetes operator CRDs into core APIs.
- **MCP & OpenAPI Tools**: Managed centrally by JKAIVerse so agents **never hold raw external API keys or bearer tokens**—credentials remain encrypted in JKAIVerse and are injected server-side at call time.

---

## Proposed Changes

### 1. Live Model Serving & Deployments (`deployments_servings/`)
- **Endpoint Validation & Health Probing**:
  - Enforce HTTPS (except explicitly allowed internal cluster/local dev hosts) and SSRF private-IP protections when registering serving endpoints.
  - `POST /api/v1/servings/{serving_id}/probe` (`servings:write`) — Probes `/health` and `/v1/models` on the target inference runtime, updates status (`active | degraded | unreachable`), and records measured latency.
- **One-Click Governance Registration**:
  - `POST /api/v1/servings/{serving_id}/register-provider` (`servings:write` + `models:write`) — Registers the active serving endpoint as a `model_governance` provider + model version so workflows and agents can immediately route traffic to self-hosted models.
- **Deployment Lifecycle Tracking**:
  - Track environment (`staging | production`), model version reference, replica/GPU metadata, and emit security audit events on lifecycle state transitions (`draft → deploying → active → retired`).

### 2. MCP Registry (`registries/` — `/mcp-registry`)
- Store server `transport` (`streamable_http` | `sse`), `endpoint_url`, encrypted auth headers (`crypto.py`), owner, and `status` (`pending_review | approved | deprecated | retired`).
- `POST /api/v1/mcp-registry/{id}/sync-tools` (`mcp:write`) — Connects via `MCPClientPort`, fetches `tools/list` JSON schemas, caches discovered tool definitions, and flags schema changes.
- Allow agents (via `PUT /api/v1/agents/{agent_id}/runtime`) to attach specific **approved** MCP tools (`mcp:<server_id>:<tool_name>`) subject to existing step/tool-call budgets and human approval policies.

### 3. OpenAPI & Function Registries (`registries/` — `/openapi-registry`, `/function-registry`)
- **OpenAPI Registry**:
  - Validate uploaded OpenAPI 3.x specs (`json`/`yaml`), extract safe `GET`/`POST` operations and parameter schemas, store encrypted API credentials, and expose approved operations to the `http_request` tool allowlist.
- **Function Registry**:
  - Map declarative server-side registered handlers (from `executions/tools/`) with typed input/output JSON Schemas for discovery in the Workflow & Agent UI builders.

---

## Verification Plan
- **Unit & Contract Tests**:
  - `MCPClientPort` mock server discovery and tool invocation tests.
  - OpenAPI 3.x spec validation and SSRF host rejection tests.
- **Integration Tests**:
  - Register a mock OpenAI-compatible serving endpoint, run `/probe`, call `/register-provider`, and generate via `/model-governance/generate`.
  - Sync tools from a local test MCP server, attach a tool to an agent runtime, execute the agent, and confirm encrypted headers are never exposed in execution logs/artifacts.
- **Commands**:
  ```powershell
  Set-Location backend
  python -m pytest tests/unit tests/integration -k "serving or deployment or registry or mcp" -q
  ```
