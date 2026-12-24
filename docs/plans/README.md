# JKAIVerse — Phased Enterprise Implementation Plans

This directory breaks the completion and enterprise hardening of **JKAIVerse** into **6 modular, independently shippable phases**, designed around the baseline requirements in [`docs/architecture/requirements.md`](../architecture/requirements.md), [`docs/architecture/overview.md`](../architecture/overview.md), [`docs/api/README.md`](../api/README.md), and [`docs/development/testing.md`](../development/testing.md).

---

## Core Design Principle: Swappable Ports & Adapters

To ensure we can adopt proven open-source components now (e.g., `pgvector`, `LiteLLM`, `@tanstack/react-query`) **and swap any of them for an in-house engine or alternative later without rewriting business logic**, every external or fast-evolving subsystem MUST sit behind an explicit **Port (Protocol / Interface)** + **Adapter Registry**:

| Subsystem | Port Interface | Initial Adapter(s) | Future / In-House Swap Path | Selection Config |
| --- | --- | --- | --- | --- |
| **Model Gateway & Routing** | `LLMGatewayPort` | `openai_compatible`, `litellm`, `mock` (non-prod) | `inhouse_gateway` (custom Rust/Python router) | `LLM_GATEWAY_BACKEND` |
| **Guardrails Engine** | `GuardrailPort` | `regex_pii_policy`, `llm_guard` | `inhouse_guardrail` / NeMo Guardrails | `GUARDRAIL_BACKEND` |
| **Evaluation Engine** | `EvaluatorPort` | `exact_contains`, `llm_judge` | `inhouse_eval` / EvalHub | `EVALUATOR_BACKEND` |
| **Vector Store (RAG)** | `VectorStorePort` | `pgvector`, `sqlite_json` (tests) | `qdrant`, `milvus`, `inhouse_vector` | `VECTOR_STORE_BACKEND` |
| **Document Extractor** | `DocumentExtractorPort` | `pypdf_markdown_text` | `docling`, `unstructured`, `inhouse_ocr` | `DOC_EXTRACTOR_BACKEND` |
| **Tool & Sandbox Runtime** | `ToolSandboxPort` | `inprocess_allowlist` | `container_sandbox`, `openshell` | `TOOL_SANDBOX_BACKEND` |
| **Frontend Data Hooks** | `src/api/hooks/*` facade | `@tanstack/react-query` (tenant-scoped) | `swr` or custom store (UI untouched) | Internal `src/api/hooks/` |
| **Secret Management** | `SecretProviderPort` | `env_fernet` (`CREDENTIAL_ENCRYPTION_KEY`) | `hashicorp_vault`, `aws_kms`, `azure_kv` | `SECRET_BACKEND` |

```mermaid
flowchart LR
  Core["Core Domain Services\n(Workflows, Agents, Governance, KB)"] --> Ports["Explicit Python Protocols\n(Ports)"]
  Ports --> A1["Initial OSS / Built-in Adapters\n(pgvector, openai_compatible / LiteLLM)"]
  Ports --> A2["Future In-House Adapters\n(Zero changes to routes/services)"]
```

### Rules for Keeping Components Swappable
1. **No vendor imports in routes or domain services**: FastAPI routes and core services (`workflows`, `agents`, `executions`, `knowledge_bases`, `model_governance`) may only import Port interfaces and normalized Pydantic DTOs—never vendor SDKs directly.
2. **Normalized domain DTOs**: Provider responses, vector hits, guardrail verdicts, and tool outputs map to internal JKAIVerse schemas before leaving the adapter.
3. **Config-driven factory selection**: Switching from e.g. `litellm` to `inhouse_gateway` requires only adding one adapter module + updating `LLM_GATEWAY_BACKEND` in environment config.
4. **Contract tests per port**: Every Port has a shared contract test suite (`backend/tests/contracts/ports/`) that both existing and future in-house adapters must pass.

---

## Implementation Phases

| Phase | Document | Scope & Outcome |
| --- | --- | --- |
| **Phase 1** | [`phase-1-frontend-architecture.md`](./phase-1-frontend-architecture.md) | Decompose the 5,704-line `AIPlatformInteractiveUI.jsx` monolith, enforce tenant-scoped query cache hygiene, wire all live APIs, remove simulated data, enable full lint/typecheck. |
| **Phase 2** | [`phase-2-execution-streaming-tools.md`](./phase-2-execution-streaming-tools.md) | Add real-time SSE execution streaming (Redis Pub/Sub), pluggable `ToolHandlerPort` (`llm_generate`, SSRF-safe `http_request`, `kb_retrieve`, `mcp_tool`), and graceful worker lease/drain handling. |
| **Phase 3** | [`phase-3-knowledge-base-rag.md`](./phase-3-knowledge-base-rag.md) | Implement real RAG pipeline behind `VectorStorePort` (`pgvector` default) + worker document ingestion from SeaweedFS + encrypted `data_integration` connectors. |
| **Phase 4** | [`phase-4-model-governance-gateway.md`](./phase-4-model-governance-gateway.md) | Introduce `LLMGatewayPort` (supporting `openai_compatible` / `litellm` / future `inhouse`), Redis atomic token & USD budgets, pre/post guardrails, LLM-as-a-judge batch evals, and live `/model-governance/analytics`. |
| **Phase 5** | [`phase-5-serving-registries.md`](./phase-5-serving-registries.md) | Wire `deployments_servings` to live inference endpoints (vLLM/Ollama/KServe/in-house) with health probing and one-click provider registration; sync `mcp-registry` and `openapi-registry` tools into agents. |
| **Phase 6** | [`phase-6-scalability-security-deployment.md`](./phase-6-scalability-security-deployment.md) | Expand CI (`ruff`, `mypy`, `pip-audit`, `npm audit`, Trivy), audit env parity (`env-auditor`), harden Helm (`HPA`, `PDB`, `NetworkPolicy`, `ServiceMonitor`, non-root security context), and verify backup/restore & rollout gates. |

---

## Dependency Order

```mermaid
flowchart LR
  P1["Phase 1: Frontend Modularization & Live APIs"] --> P2["Phase 2: SSE Streaming & Pluggable Tools"]
  P2 --> P3["Phase 3: Knowledge Base (RAG) & Connectors"]
  P2 --> P4["Phase 4: Swappable Model Gateway, Budgets & Evals"]
  P3 --> P5["Phase 5: Serving & MCP/OpenAPI Registries"]
  P4 --> P5
  P5 --> P6["Phase 6: K8s Scalability, CI & Deployment Hardening"]
```

> **Change Management**: Each phase document is self-contained and designed to be updated independently as research evolves (for example, swapping `LiteLLM` in Phase 4 or `pgvector` in Phase 3 for an in-house component).
