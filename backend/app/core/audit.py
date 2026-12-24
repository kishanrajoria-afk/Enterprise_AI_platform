import json
import re
import uuid

from sqlalchemy import text

from app.core.request_context import get_request_context
from app.db.database import get_connection

_SQL_MUTATION = re.compile(
    r"^\s*(INSERT(?:\s+OR\s+(?:REPLACE|IGNORE))?|UPDATE|DELETE)\s+"
    r"(?:INTO\s+|FROM\s+)?[\"`\[]?([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)
_AUDITED_TABLES = {
    "api_keys",
    "domain_resources",
    "execution_artifacts",
    "execution_events",
    "execution_steps",
    "external_identities",
    "executions",
    "agent_memory",
    "governance_policies",
    "governed_models",
    "model_evaluation_runs",
    "model_invocations",
    "model_evaluation_cases",
    "model_providers",
    "model_routes",
    "projects",
    "prompt_versions",
    "project_members",
    "stored_objects",
    "tenant_memberships",
    "tenants",
    "user_sessions",
    "users",
    "login_challenges",
    "webhook_endpoints",
    "workflow_versions",
    "agent_runtime_configs",
}


def audit_sql_mutation(connection, sql: str) -> None:
    context = get_request_context()
    match = _SQL_MUTATION.match(sql)
    if context is None or not context.actor_id or match is None:
        return
    operation, table = match.groups()
    table = table.lower()
    if table not in _AUDITED_TABLES:
        return
    operation = operation.upper().split()[0]
    action = {
        "INSERT": "create",
        "UPDATE": "update",
        "DELETE": "delete",
    }[operation]
    connection.execute(
        text("""
        INSERT INTO security_audit_events
            (id, tenant_id, actor_id, request_id, action, target_type, method, path, details_json)
        VALUES (:id, :tenant_id, :actor_id, :request_id, :action, :target_type, :method, :path, :details)
        """),
        {
            "id": f"audit_{uuid.uuid4().hex}",
            "tenant_id": context.tenant_id,
            "actor_id": context.actor_id,
            "request_id": context.request_id,
            "action": action,
            "target_type": table,
            "method": context.method,
            "path": context.path,
            "details": json.dumps({"source": "database_mutation"}),
        },
    )


def record_security_event(
    *,
    action: str,
    target_type: str,
    actor_id: str | None,
    tenant_id: str | None,
    details: dict | None = None,
) -> None:
    context = get_request_context()
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO security_audit_events
            (id, tenant_id, actor_id, request_id, action, target_type, method, path, details_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"audit_{uuid.uuid4().hex}",
                tenant_id,
                actor_id,
                context.request_id if context else None,
                action,
                target_type,
                context.method if context else None,
                context.path if context else None,
                json.dumps(details or {}, separators=(",", ":"), default=str),
            ),
        )


def list_security_events(tenant_id: str, limit: int = 100) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, actor_id, request_id, action, target_type, method, path,
            status_code, details_json, created_at
            FROM security_audit_events WHERE tenant_id = ?
            ORDER BY created_at DESC, id DESC LIMIT ?""",
            (tenant_id, min(max(limit, 1), 500)),
        ).fetchall()
    return [
        {
            **dict(row),
            "details": json.loads(row["details_json"]),
        }
        for row in rows
    ]
