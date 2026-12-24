import json
import uuid
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.object_storage import put_bytes
from app.core.request_context import get_current_tenant_id
from app.db.database import get_connection


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def _now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def _to_execution(row) -> dict:
    return {
        "id": row["id"],
        "resource_kind": row["resource_kind"],
        "resource_id": row["resource_id"],
        "definition_version": row["definition_version"],
        "status": row["status"],
        "input": json.loads(row["input_json"]),
        "output": json.loads(row["output_json"]) if row["output_json"] else None,
        "error": row["error"],
        "attempt": row["attempt"],
        "max_attempts": row["max_attempts"],
        "retry_delay_seconds": row["retry_delay_seconds"],
        "scheduled_at": row["scheduled_at"],
        "trace_id": row["trace_id"],
        "created_at": row["created_at"],
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
        "owner_id": row["owner_id"],
        "tenant_id": row["tenant_id"],
        "cancel_requested": bool(row["cancel_requested"]),
        "config": json.loads(row["config_json"]),
    }


def get_owned_resource(resource_kind: str, resource_id: str, user_id: str):
    domain = "workflows" if resource_kind == "workflow" else "agents"
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT dr.*
            FROM domain_resources dr
            WHERE dr.id = ? AND dr.domain = ?
              AND dr.tenant_id = ?
              AND (
                dr.owner_id = ?
                OR EXISTS (
                    SELECT 1 FROM project_members pm
                    JOIN projects p ON p.id = pm.project_id
                    JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                    WHERE pm.project_id = dr.project_id AND pm.user_id = ?
                      AND p.tenant_id = dr.tenant_id
                )
              )
            """,
            (resource_id, domain, get_current_tenant_id(), user_id, user_id),
        ).fetchone()


def save_workflow_version(workflow_id: str, version: str, config: dict, user_id: str) -> dict:
    version_id = _id("wfv")
    config_json = json.dumps(config, separators=(",", ":"), sort_keys=True)
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO workflow_versions (id, workflow_id, version, config_json, created_by)
            VALUES (?, ?, ?, ?, ?)
            """,
            (version_id, workflow_id, version, config_json, user_id),
        )
        row = connection.execute(
            "SELECT * FROM workflow_versions WHERE id = ?", (version_id,)
        ).fetchone()
    return {
        "workflow_id": row["workflow_id"],
        "version": row["version"],
        **json.loads(row["config_json"]),
        "created_by": row["created_by"],
        "created_at": row["created_at"],
    }


def get_workflow_version(workflow_id: str, version: str | None = None):
    with get_connection() as connection:
        if version:
            row = connection.execute(
                """
                SELECT * FROM workflow_versions
                WHERE workflow_id = ? AND version = ?
                """,
                (workflow_id, version),
            ).fetchone()
        else:
            row = connection.execute(
                """
                SELECT * FROM workflow_versions
                WHERE workflow_id = ?
                ORDER BY created_at DESC LIMIT 1
                """,
                (workflow_id,),
            ).fetchone()
    if row is None:
        return None
    return {
        "workflow_id": row["workflow_id"],
        "version": row["version"],
        **json.loads(row["config_json"]),
        "created_by": row["created_by"],
        "created_at": row["created_at"],
    }


def list_workflow_versions(workflow_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM workflow_versions WHERE workflow_id = ? ORDER BY created_at DESC",
            (workflow_id,),
        ).fetchall()
    return [
        {
            "workflow_id": row["workflow_id"],
            "version": row["version"],
            **json.loads(row["config_json"]),
            "created_by": row["created_by"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def save_agent_runtime_config(agent_id: str, config: dict, user_id: str) -> dict:
    encoded = json.dumps(config, separators=(",", ":"), sort_keys=True)
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT agent_id FROM agent_runtime_configs WHERE agent_id = ?",
            (agent_id,),
        ).fetchone()
        if existing:
            connection.execute(
                """
                UPDATE agent_runtime_configs
                SET config_json = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP
                WHERE agent_id = ?
                """,
                (encoded, user_id, agent_id),
            )
        else:
            connection.execute(
                """
                INSERT INTO agent_runtime_configs (agent_id, config_json, updated_by)
                VALUES (?, ?, ?)
                """,
                (agent_id, encoded, user_id),
            )
    return get_agent_runtime_config(agent_id)


def get_agent_runtime_config(agent_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM agent_runtime_configs WHERE agent_id = ?", (agent_id,)
        ).fetchone()
    if row is None:
        return None
    return {
        "agent_id": row["agent_id"],
        **json.loads(row["config_json"]),
        "updated_by": row["updated_by"],
        "updated_at": row["updated_at"],
    }


def get_recent_agent_memory(agent_id: str, limit: int = 20) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT content_json, created_at FROM agent_memory
            WHERE agent_id = ? ORDER BY created_at DESC LIMIT ?
            """,
            (agent_id, limit),
        ).fetchall()
    return [
        {"content": json.loads(row["content_json"]), "created_at": row["created_at"]}
        for row in reversed(rows)
    ]


def create_execution(
    *,
    resource_kind: str,
    resource_id: str,
    definition_version: str | None,
    owner_id: str,
    input_data: dict,
    runtime_config: dict,
    max_attempts: int,
    retry_delay_seconds: int,
    scheduled_at: str | None,
    idempotency_key: str | None,
):
    with get_connection() as connection:
        if idempotency_key:
            existing = connection.execute(
                """
                SELECT * FROM executions
                WHERE owner_id = ? AND tenant_id = ? AND idempotency_key = ?
                """,
                (owner_id, get_current_tenant_id(), idempotency_key),
            ).fetchone()
            if existing:
                return _to_execution(existing)

        execution_id = _id("exec")
        trace_id = _id("trace")
        now = _now()
        due_at = scheduled_at or now
        connection.execute(
            """
            INSERT INTO executions (
                id, resource_kind, resource_id, definition_version, owner_id, tenant_id,
                status, input_json, config_json, attempt, max_attempts,
                retry_delay_seconds, scheduled_at, next_attempt_at,
                cancel_requested, idempotency_key, trace_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, 0, ?, ?, ?, ?, 0, ?, ?, ?, ?)
            """,
            (
                execution_id,
                resource_kind,
                resource_id,
                definition_version,
                owner_id,
                get_current_tenant_id(),
                json.dumps(input_data),
                json.dumps(runtime_config),
                max_attempts,
                retry_delay_seconds,
                scheduled_at,
                due_at,
                idempotency_key,
                trace_id,
                now,
                now,
            ),
        )
        row = connection.execute(
            "SELECT * FROM executions WHERE id = ?", (execution_id,)
        ).fetchone()
    return _to_execution(row)


def heartbeat_execution(execution_id: str, worker_id: str):
    lease_expiry = (
        datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=60)
    ).isoformat(timespec="seconds")
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE executions SET lease_until = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND worker_id = ? AND status = 'running'
            """,
            (lease_expiry, execution_id, worker_id),
        )


def get_execution(execution_id: str, user_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM executions WHERE id = ? AND owner_id = ? AND tenant_id = ?",
            (execution_id, user_id, get_current_tenant_id()),
        ).fetchone()
    return _to_execution(row) if row else None


def get_execution_internal(execution_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM executions WHERE id = ?", (execution_id,)
        ).fetchone()
    return _to_execution(row) if row else None


def list_executions(user_id: str, resource_kind: str | None = None, resource_id: str | None = None):
    clauses = ["owner_id = ?", "tenant_id = ?"]
    params: list = [user_id, get_current_tenant_id()]
    if resource_kind:
        clauses.append("resource_kind = ?")
        params.append(resource_kind)
    if resource_id:
        clauses.append("resource_id = ?")
        params.append(resource_id)
    with get_connection() as connection:
        rows = connection.execute(
            f"SELECT * FROM executions WHERE {' AND '.join(clauses)} ORDER BY created_at DESC LIMIT 200",
            tuple(params),
        ).fetchall()
    return [_to_execution(row) for row in rows]


def request_cancel(execution_id: str, user_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE executions
            SET cancel_requested = 1,
                status = CASE WHEN status IN ('pending', 'waiting_approval') THEN 'cancelled' ELSE status END,
                completed_at = CASE WHEN status IN ('pending', 'waiting_approval') THEN ? ELSE completed_at END,
                worker_id = CASE WHEN status IN ('pending', 'waiting_approval') THEN NULL ELSE worker_id END,
                lease_until = CASE WHEN status IN ('pending', 'waiting_approval') THEN NULL ELSE lease_until END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND owner_id = ? AND tenant_id = ?
              AND status IN ('pending', 'running', 'waiting_approval')
            """,
            (_now(), execution_id, user_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0


def resume_execution(execution_id: str, user_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE executions
            SET status = 'pending', error = NULL, cancel_requested = 0,
                next_attempt_at = ?, completed_at = NULL, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND owner_id = ? AND tenant_id = ?
              AND status IN ('failed', 'cancelled')
            """,
            (_now(), execution_id, user_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0


def get_due_execution(worker_id: str):
    now = _now()
    lease_expiry = (
        datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=60)
    ).isoformat(timespec="seconds")
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM executions
            WHERE (status = 'pending' AND next_attempt_at <= ?)
               OR (status = 'running' AND lease_until < ?)
            ORDER BY next_attempt_at, created_at LIMIT 1
            """,
            (now, now),
        ).fetchone()
        if row is None:
            return None
        cursor = connection.execute(
            """
            UPDATE executions
            SET status = 'running', attempt = attempt + 1,
                worker_id = ?, lease_until = ?,
                started_at = COALESCE(started_at, ?), updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND (
                status = 'pending' OR (status = 'running' AND lease_until < ?)
            )
            """,
            (worker_id, lease_expiry, now, row["id"], now),
        )
        if cursor.rowcount != 1:
            return None
        row = connection.execute(
            "SELECT * FROM executions WHERE id = ?", (row["id"],)
        ).fetchone()
    return _to_execution(row)


def set_execution_status(execution_id: str, status: str, *, error=None, output=None):
    completed_at = _now() if status in ("succeeded", "failed", "cancelled") else None
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE executions
            SET status = ?, error = ?, output_json = ?, completed_at = ?,
                worker_id = NULL, lease_until = NULL, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                status,
                error,
                json.dumps(output) if output is not None else None,
                completed_at,
                execution_id,
            ),
        )


def schedule_retry(execution_id: str, attempt_at: str, error: str):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE executions SET status = 'pending', error = ?,
                next_attempt_at = ?, completed_at = NULL,
                worker_id = NULL, lease_until = NULL, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (error, attempt_at, execution_id),
        )


def get_completed_step(execution_id: str, step_index: int):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM execution_steps
            WHERE execution_id = ? AND step_index = ? AND status = 'succeeded'
            ORDER BY attempt DESC LIMIT 1
            """,
            (execution_id, step_index),
        ).fetchone()
    return row


def start_step(execution: dict, step_index: int, step: dict, step_input: dict):
    step_id = _id("step")
    step_trace_id = _id("span")
    now = _now()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO execution_steps
                (id, execution_id, attempt, step_index, name, tool, status,
                 input_json, trace_id, started_at)
            VALUES (?, ?, ?, ?, ?, ?, 'running', ?, ?, ?)
            """,
            (
                step_id,
                execution["id"],
                execution["attempt"],
                step_index,
                step["name"],
                step["tool"],
                json.dumps(step_input),
                step_trace_id,
                now,
            ),
        )
    add_event(execution["id"], "step_started", f"Started step {step['name']}", step_trace_id, step_id)
    return step_id, step_trace_id


def finish_step(
    execution_id: str,
    step_id: str,
    trace_id: str,
    *,
    owner_id: str,
    status: str,
    output=None,
    error=None,
    artifact_name: str | None = None,
):
    artifact_id = _id("art") if artifact_name and output is not None else None
    content_json = json.dumps(output) if artifact_id else None
    object_key = None
    if artifact_id and settings.object_storage_enabled:
        object_key = f"artifacts/{owner_id}/{execution_id}/{artifact_id}.json"
        put_bytes(object_key, content_json.encode("utf-8"), "application/json")
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE execution_steps SET status = ?, output_json = ?, error = ?, completed_at = ?
            WHERE id = ?
            """,
            (
                status,
                json.dumps(output) if output is not None else None,
                error,
                _now(),
                step_id,
            ),
        )
        if artifact_id:
            connection.execute(
                """
                INSERT INTO execution_artifacts
                    (id, execution_id, step_id, name, media_type, content_json, object_key)
                VALUES (?, ?, ?, ?, 'application/json', ?, ?)
                """,
                (artifact_id, execution_id, step_id, artifact_name, content_json, object_key),
            )
    add_event(
        execution_id,
        f"step_{status}",
        error or f"Step {status}",
        trace_id,
        step_id,
        {"output": output} if output is not None else {},
    )


def add_event(
    execution_id: str,
    event_type: str,
    message: str,
    trace_id: str,
    step_id: str | None = None,
    data: dict | None = None,
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO execution_events
                (id, execution_id, step_id, event_type, message, data_json, trace_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (_id("evt"), execution_id, step_id, event_type, message, json.dumps(data or {}), trace_id),
        )


def list_execution_steps(execution_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM execution_steps WHERE execution_id = ? ORDER BY attempt, step_index",
            (execution_id,),
        ).fetchall()
    return [
        {
            **dict(row),
            "input": json.loads(row["input_json"]),
            "output": json.loads(row["output_json"]) if row["output_json"] else None,
        }
        for row in rows
    ]


def list_execution_events(execution_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM execution_events WHERE execution_id = ? ORDER BY created_at, id",
            (execution_id,),
        ).fetchall()
    return [
        {
            **dict(row),
            "data": json.loads(row["data_json"]),
        }
        for row in rows
    ]


def list_execution_artifacts(execution_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM execution_artifacts WHERE execution_id = ? ORDER BY created_at, id",
            (execution_id,),
        ).fetchall()
    return [
        {
            **dict(row),
            "content": json.loads(row["content_json"]),
        }
        for row in rows
    ]


def approve_execution(execution_id: str, user_id: str, approved: bool, comment: str):
    execution = get_execution(execution_id, user_id)
    if not execution or execution["status"] != "waiting_approval":
        return False
    with get_connection() as connection:
        step = connection.execute(
            """
            SELECT * FROM execution_steps
            WHERE execution_id = ? AND status = 'waiting_approval'
            ORDER BY attempt DESC, step_index DESC LIMIT 1
            """,
            (execution_id,),
        ).fetchone()
        if not step:
            return False
        connection.execute(
            """
            UPDATE execution_steps SET status = ?, output_json = ?, completed_at = ?
            WHERE id = ?
            """,
            (
                "succeeded" if approved else "failed",
                json.dumps({"approved": approved, "comment": comment}),
                _now(),
                step["id"],
            ),
        )
        connection.execute(
            """
            UPDATE executions SET status = ?, error = ?, next_attempt_at = ?,
                completed_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                "pending" if approved else "failed",
                None if approved else "Human approval rejected",
                _now(),
                None if approved else _now(),
                _now(),
                execution_id,
            ),
        )
    add_event(
        execution_id,
        "approval_decided",
        "Human approval granted" if approved else "Human approval rejected",
        execution["trace_id"],
        step["id"],
        {"approved": approved, "comment": comment},
    )
    return True


def store_agent_memory(agent_id: str, execution_id: str, content: dict):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO agent_memory (id, agent_id, execution_id, content_json)
            VALUES (?, ?, ?, ?)
            """,
            (_id("mem"), agent_id, execution_id, json.dumps(content)),
        )
