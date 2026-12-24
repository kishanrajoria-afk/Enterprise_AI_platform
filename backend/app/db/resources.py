import json
import uuid
from typing import Any

from app.db.database import get_connection
from app.core.request_context import get_current_actor_id, get_current_tenant_id


def _to_resource(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "domain": row["domain"],
        "name": row["name"],
        "description": row["description"],
        "project_id": row["project_id"],
        "owner_id": row["owner_id"],
        "data": json.loads(row["data"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_domain_resources(domain: str, owner_id: str | None = None) -> list[dict[str, Any]]:
    tenant_id = get_current_tenant_id()
    actor_id = get_current_actor_id()
    with get_connection() as connection:
        if owner_id and actor_id:
            rows = connection.execute(
                """SELECT DISTINCT dr.* FROM domain_resources dr
                WHERE dr.domain = ? AND dr.tenant_id = ? AND (
                    dr.owner_id = ? OR EXISTS (
                        SELECT 1 FROM project_members pm
                        JOIN projects p ON p.id = pm.project_id
                        JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                        WHERE pm.project_id = dr.project_id AND pm.user_id = ?
                          AND p.tenant_id = dr.tenant_id
                    )
                ) ORDER BY dr.name""",
                (domain, tenant_id, owner_id, actor_id),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM domain_resources WHERE domain = ? AND tenant_id = ? ORDER BY name",
                (domain, tenant_id),
            ).fetchall()
    return [_to_resource(row) for row in rows]


def get_domain_resource(domain: str, resource_id: str) -> dict[str, Any] | None:
    actor_id = get_current_actor_id()
    tenant_id = get_current_tenant_id()
    with get_connection() as connection:
        row = connection.execute(
            """SELECT dr.* FROM domain_resources dr
            WHERE dr.domain = ? AND dr.id = ? AND dr.tenant_id = ?
              AND (dr.owner_id = ? OR EXISTS (
                SELECT 1 FROM project_members pm
                JOIN projects p ON p.id = pm.project_id
                JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                WHERE pm.project_id = dr.project_id AND pm.user_id = ?
                  AND p.tenant_id = dr.tenant_id
              ))""",
            (domain, resource_id, tenant_id, actor_id, actor_id),
        ).fetchone()
    return _to_resource(row) if row else None


def create_domain_resource(
    domain: str,
    data: Any,
    owner_id: str | None = None,
) -> dict[str, Any]:
    resource_id = f"{domain[:3]}_{uuid.uuid4().hex[:12]}"
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required to create a domain resource")
    dumped = getattr(data, "model_dump", lambda: dict(data))()
    payload = dict(dumped.get("data") or {})
    payload.update(
        {
            key: value
            for key, value in dumped.items()
            if key not in ("name", "description", "project_id", "data")
        }
    )
    with get_connection() as connection:
        project_id = getattr(data, "project_id", None)
        if project_id:
            project = connection.execute(
                "SELECT 1 FROM projects WHERE id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            ).fetchone()
            if project is None:
                from fastapi import HTTPException

                raise HTTPException(status_code=404, detail="Project not found")
        connection.execute(
            """
            INSERT INTO domain_resources
                (id, domain, name, description, project_id, owner_id, tenant_id, data)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resource_id,
                domain,
                data.name,
                getattr(data, "description", ""),
                getattr(data, "project_id", None),
                owner_id,
                tenant_id,
                json.dumps(payload, default=str),
            ),
        )
    return get_domain_resource(domain, resource_id)


def update_domain_resource(domain: str, resource_id: str, data: Any) -> dict[str, Any] | None:
    existing = get_domain_resource(domain, resource_id)
    if not existing:
        return None
    updates = {}
    if getattr(data, "name", None) is not None:
        updates["name"] = data.name
    if getattr(data, "description", None) is not None:
        updates["description"] = data.description
    if getattr(data, "project_id", None) is not None:
        if data.project_id:
            with get_connection() as connection:
                project = connection.execute(
                    "SELECT 1 FROM projects WHERE id = ? AND tenant_id = ?",
                    (data.project_id, get_current_tenant_id()),
                ).fetchone()
            if project is None:
                from fastapi import HTTPException

                raise HTTPException(status_code=404, detail="Project not found")
        updates["project_id"] = data.project_id
    dumped = getattr(data, "model_dump", lambda: dict(data))()
    payload = dict(dumped.get("data") or {}) if dumped.get("data") is not None else {}
    payload.update(
        {
            key: value
            for key, value in dumped.items()
            if key not in ("name", "description", "project_id", "data") and value is not None
        }
    )
    if payload:
        combined = {**existing["data"], **payload}
    else:
        combined = None

    with get_connection() as connection:
        if updates:
            set_clause = ", ".join(f"{key} = ?" for key in updates)
            values = list(updates.values()) + [domain, resource_id, get_current_tenant_id()]
            connection.execute(
                f"UPDATE domain_resources SET {set_clause}, updated_at=CURRENT_TIMESTAMP "
                "WHERE domain = ? AND id = ? AND tenant_id = ?",
                values,
            )
        if combined is not None:
            connection.execute(
                "UPDATE domain_resources SET data = ?, updated_at=CURRENT_TIMESTAMP "
                "WHERE domain = ? AND id = ? AND tenant_id = ?",
                (json.dumps(combined, default=str), domain, resource_id, get_current_tenant_id()),
            )
    return get_domain_resource(domain, resource_id)


def delete_domain_resource(domain: str, resource_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """DELETE FROM domain_resources WHERE domain = ? AND id = ? AND tenant_id = ?
            AND (owner_id = ? OR EXISTS (
                SELECT 1 FROM project_members pm
                JOIN projects p ON p.id = pm.project_id
                JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                WHERE pm.project_id = domain_resources.project_id AND pm.user_id = ?
                  AND p.tenant_id = domain_resources.tenant_id
            ))""",
            (domain, resource_id, get_current_tenant_id(), get_current_actor_id(), get_current_actor_id()),
        )
    return cursor.rowcount > 0
