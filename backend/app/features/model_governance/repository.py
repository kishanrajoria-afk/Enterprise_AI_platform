import json
import uuid

from app.db.database import get_connection
from app.core.request_context import get_current_tenant_id


def _tenant_id() -> str:
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required for model governance")
    return tenant_id


def new_id() -> str:
    return uuid.uuid4().hex


def _dict(row):
    return dict(row) if row else None


def list_owned(table: str, owner_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE owner_id = ? AND tenant_id = ? ORDER BY created_at DESC",
            (owner_id, _tenant_id()),
        ).fetchall()
    return [dict(row) for row in rows]


def get_owned(table: str, record_id: str, owner_id: str):
    with get_connection() as conn:
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND owner_id = ? AND tenant_id = ?",
            (record_id, owner_id, _tenant_id()),
        ).fetchone()
    return _dict(row)


def create_provider(owner_id: str, name: str, adapter: str, base_url: str, ciphertext: str | None, hint: str | None):
    provider_id = new_id()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO model_providers
            (id, owner_id, tenant_id, name, adapter, base_url, credential_ciphertext, credential_hint, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (provider_id, owner_id, _tenant_id(), name, adapter, base_url, ciphertext, hint, True),
        )
    return get_owned("model_providers", provider_id, owner_id)


def rotate_provider_credential(provider_id: str, owner_id: str, ciphertext: str, hint: str):
    with get_connection() as conn:
        result = conn.execute(
            """UPDATE model_providers SET credential_ciphertext = ?, credential_hint = ?,
            updated_at = CURRENT_TIMESTAMP WHERE id = ? AND owner_id = ? AND tenant_id = ?
            AND adapter = 'openai_compatible'""",
            (ciphertext, hint, provider_id, owner_id, _tenant_id()),
        )
    return get_owned("model_providers", provider_id, owner_id) if result.rowcount else None


def create_model(owner_id: str, data):
    model_id = new_id()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO governed_models
            (id, owner_id, tenant_id, provider_id, name, provider_model, version, input_cost_per_million,
             output_cost_per_million, context_window, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (model_id, owner_id, _tenant_id(), data.provider_id, data.name, data.provider_model, data.version,
             data.input_cost_per_million, data.output_cost_per_million, data.context_window, True),
        )
    return get_owned("governed_models", model_id, owner_id)


def create_prompt(owner_id: str, data):
    prompt_id = new_id()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO prompt_versions
            (id, owner_id, tenant_id, name, version, system_prompt, user_template)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (prompt_id, owner_id, _tenant_id(), data.name, data.version, data.system_prompt, data.user_template),
        )
    return get_owned("prompt_versions", prompt_id, owner_id)


def create_route(owner_id: str, data):
    route_id = new_id()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO model_routes
            (id, owner_id, tenant_id, name, strategy, model_ids_json, fallback_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (route_id, owner_id, _tenant_id(), data.name, data.strategy, json.dumps(data.model_ids), data.fallback_enabled),
        )
    return get_owned("model_routes", route_id, owner_id)


def get_models_for_route(owner_id: str, route: dict) -> list[dict]:
    model_ids = json.loads(route["model_ids_json"])
    if not model_ids:
        return []
    placeholders = ", ".join("?" for _ in model_ids)
    with get_connection() as conn:
        rows = conn.execute(
            f"""SELECT m.*, p.adapter, p.base_url, p.credential_ciphertext
            FROM governed_models m JOIN model_providers p ON p.id = m.provider_id
            WHERE m.owner_id = ? AND p.owner_id = ? AND m.tenant_id = ? AND p.tenant_id = ?
            AND m.is_active = 1 AND p.is_active = 1
            AND m.id IN ({placeholders})""",
            tuple([owner_id, owner_id, _tenant_id(), _tenant_id()] + model_ids),
        ).fetchall()
    model_map = {row["id"]: dict(row) for row in rows}
    models = [model_map[model_id] for model_id in model_ids if model_id in model_map]
    if route["strategy"] == "lowest_cost":
        models.sort(key=lambda model: (model["input_cost_per_million"] + model["output_cost_per_million"], model["id"]))
    return models


def save_invocation(record: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO model_invocations
            (id, owner_id, tenant_id, route_id, provider_id, model_id, prompt_version_id, status, latency_ms,
             input_tokens, output_tokens, cost, quality_score, guardrail_decisions_json, error_code)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                record["id"], record["owner_id"], _tenant_id(), record.get("route_id"), record.get("provider_id"),
                record.get("model_id"), record.get("prompt_version_id"), record["status"],
                record.get("latency_ms", 0), record.get("input_tokens", 0), record.get("output_tokens", 0),
                record.get("cost", 0), record.get("quality_score"),
                json.dumps(record.get("guardrail_decisions", [])), record.get("error_code"),
            ),
        )


def list_invocations(owner_id: str) -> list[dict]:
    records = list_owned("model_invocations", owner_id)
    for record in records:
        record["guardrail_decisions"] = json.loads(record.pop("guardrail_decisions_json"))
    return records


def update_invocation_quality(invocation_id: str, score: float) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE model_invocations SET quality_score = ? WHERE id = ? AND tenant_id = ?",
            (score, invocation_id, _tenant_id()),
        )


def save_evaluation(owner_id: str, prompt_version_id: str | None, route_id: str, evaluation_type: str, cases: list[dict]):
    run_id = new_id()
    passed_count = sum(case["passed"] for case in cases)
    mean_score = sum(case["score"] for case in cases) / len(cases)
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO model_evaluation_runs
            (id, owner_id, tenant_id, prompt_version_id, route_id, evaluation_type, case_count, passed_count, mean_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (run_id, owner_id, _tenant_id(), prompt_version_id, route_id, evaluation_type, len(cases), passed_count, mean_score),
        )
        for index, case in enumerate(cases):
            conn.execute(
                """INSERT INTO model_evaluation_cases (id, run_id, case_index, passed, score, result_json)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (new_id(), run_id, index, case["passed"], case["score"], json.dumps(case)),
            )
    return {
        "id": run_id, "evaluation_type": evaluation_type, "case_count": len(cases),
        "passed_count": passed_count, "mean_score": mean_score,
        "cases": [{"index": index, "passed": case["passed"], "score": case["score"]}
                  for index, case in enumerate(cases)],
    }


def get_policy(owner_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM governance_policies WHERE owner_id = ? AND tenant_id = ?",
            (owner_id, _tenant_id()),
        ).fetchone()
    if row is None:
        return {
            "owner_id": owner_id,
            "tenant_id": _tenant_id(),
            "policy_json": json.dumps({
                "pii_action": "redact", "moderation_terms": [], "blocked_terms": [],
                "max_input_characters": 20000, "max_output_characters": 40000,
            }),
            "updated_at": None,
        }
    return dict(row)


def put_policy(owner_id: str, policy: dict):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO governance_policies (owner_id, tenant_id, policy_json, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(owner_id, tenant_id) DO UPDATE SET
                policy_json = excluded.policy_json, updated_at = CURRENT_TIMESTAMP""",
            (owner_id, _tenant_id(), json.dumps(policy)),
        )
    return get_policy(owner_id)
