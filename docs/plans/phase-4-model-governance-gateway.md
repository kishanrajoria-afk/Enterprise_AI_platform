# Phase 4 — Swappable Model Gateway, Guardrails, Budgets & Evaluations

## Goal
Evolve [`backend/app/features/model_governance/`](../../backend/app/features/model_governance/) into a full enterprise AI Gateway and evaluation engine—supporting **atomic tenant/API-key budgets**, **pre/post runtime guardrails**, **LLM-as-a-judge & batch evaluations**, and **live analytics**—while keeping the underlying model proxy (e.g., `openai_compatible`, `litellm`, or a future **in-house gateway**) 100% swappable behind an internal Port.

---

## Swappable Design Boundaries (Replaceable Without Core Rewrites)

```python
# backend/app/features/model_governance/ports.py
from typing import Any, Protocol


class LLMGatewayPort(Protocol):
    adapter_name: str
    def generate(
        self,
        provider_config: dict[str, Any],
        model_config: dict[str, Any],
        messages: list[dict[str, str]],
        params: dict[str, Any],
        decrypted_credential: str | None,
    ) -> dict[str, Any]:
        """Returns normalized {text, usage: {prompt_tokens, completion_tokens}, latency_ms, raw_status}."""
        ...

    def embed(
        self,
        provider_config: dict[str, Any],
        model_config: dict[str, Any],
        texts: list[str],
        decrypted_credential: str | None,
    ) -> list[list[float]]: ...


class GuardrailPort(Protocol):
    def inspect_input(self, text: str, policy: dict[str, Any]) -> dict[str, Any]: ...
    def inspect_output(self, text: str, policy: dict[str, Any]) -> dict[str, Any]: ...


class EvaluatorPort(Protocol):
    def score(self, case: dict[str, Any], actual_output: str, context: dict[str, Any]) -> dict[str, Any]: ...
```

### How Swapping LiteLLM → In-House Gateway Works
1. **Today**: `LLM_GATEWAY_BACKEND=openai_compatible` (or `litellm` adapter for 100+ providers such as OpenAI, Azure, Anthropic, Bedrock, Vertex, vLLM, Ollama).
2. **Later (after in-house research)**: Implement `InHouseGatewayAdapter(LLMGatewayPort)` in `backend/app/features/model_governance/adapters/inhouse_gateway.py`, register it in `GATEWAY_REGISTRY`, and change `LLM_GATEWAY_BACKEND=inhouse` in env config.
3. **Zero Ripple Effect**: `routes.py`, `service.py`, `executions/tools/llm_generate.py`, `knowledge_bases`, and the frontend UI only consume normalized `LLMGatewayPort` DTOs (`text`, `usage`, `latency_ms`, `cost_usd`).

---

## Proposed Changes

### 1. Gateway Adapters & Fallback Routing (`model_governance/adapters/`)
- `openai_compatible.py`: Hardened existing HTTPS adapter (30s timeout, connection pooling, normalized error classification for retry/fallback).
- `litellm_adapter.py`: Optional pluggable adapter wrapping LiteLLM for multi-provider translation (OpenAI, Anthropic, Azure, Bedrock, Ollama) while enforcing JKAIVerse's encrypted credential vault (`crypto.py`) rather than storing keys in LiteLLM's own DB.
- `mock_adapter.py`: Deterministic non-production adapter (blocked when `ENVIRONMENT=production`, per [`docs/architecture/requirements.md`](../architecture/requirements.md)).
- **Route Fallback & Circuit Breaker**: On `429`/`5xx`/timeout from primary model, automatically fail over to secondary route candidates if `fallback_enabled=True`, tracking circuit state in Redis.

### 2. Atomic Token, Rate & Spend Budgets (`model_governance/budgets.py`)
- Add per-tenant, per-project, and per-API-key budget limits (`daily_usd_limit`, `monthly_usd_limit`, `rpm_limit`, `tpm_limit`).
- Track real-time spend & token counters atomically in Redis (Lua script / `INCRBYFLOAT` with TTL) backed by durable SQL ledger summaries.
- Return `429 Too Many Requests` with clear `X-Budget-Reset` / `detail` when limits are exceeded.

### 3. Pre/Post Runtime Guardrails (`model_governance/guardrails/`)
- Extend `PUT /api/v1/model-governance/policy`:
  - **Pre-call checks**: PII detection (email, phone, SSN, payment card, JWT/API key patterns) with `block` or `redact` action; prompt-injection/jailbreak pattern screening; `max_input_bytes`.
  - **Post-call checks**: Moderation/blocked terms, toxicity/policy check, optional JSON Schema structural validation for agent outputs.
  - Persist only guardrail decisions & counts—never raw prompt/response text (preserving privacy rule in [`docs/api/README.md`](../api/README.md)).

### 4. Evaluation Engine v2 & Live Analytics
- **Batch & LLM-as-a-Judge Evaluations**:
  - `POST /api/v1/model-governance/evaluations/batch` (`models:evaluate`) — Enqueues dataset-backed evaluation runs (`storage_object_id` CSV/JSONL) to the worker.
  - Add `llm_judge` rubric scoring (faithfulness, relevance, groundedness, safety) alongside existing `exact_match` and `contains`.
  - `GET /api/v1/model-governance/evaluations` & `GET /api/v1/model-governance/evaluations/{run_id}` — Run history and A/B regression comparison across prompt/model versions.
- **Live Analytics Endpoint**:
  - `GET /api/v1/model-governance/analytics?window=24h|7d|30d` (`models:read`) — Aggregated request counts, p50/p95 latency, error rates, token totals, estimated USD cost, and guardrail trigger breakdown (feeds Phase 1 live dashboard charts).

---

## Verification Plan
- **Contract Tests**: Shared `LLMGatewayPort` contract test suite verifying `openai_compatible`, `litellm_adapter`, and `mock_adapter` emit identical normalized DTOs and handle `429`/timeout uniformly.
- **Integration Tests**:
  - Budget exhaustion test returning `429` after exceeding `daily_usd_limit`.
  - PII `redact` vs `block` policy test verifying secrets/emails are scrubbed before reaching the adapter and raw text is never saved to `model_invocations`.
  - Fallback route test when primary mock endpoint raises `503`.
  - Batch evaluation run via worker + analytics aggregation accuracy check.
- **Commands**:
  ```powershell
  Set-Location backend
  python -m pytest tests/contracts tests/integration/test_model_governance.py -q
  ```
