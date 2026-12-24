import uuid

from app.db.database import get_connection
from app.core.request_context import get_current_tenant_id


def create_object(
    *,
    owner_id: str,
    project_id: str | None,
    category: str,
    object_key: str,
    file_name: str,
    content_type: str,
    size_bytes: int,
    sha256: str,
) -> dict:
    object_id = f"obj_{uuid.uuid4().hex}"
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO stored_objects
            (id, owner_id, tenant_id, project_id, category, object_key, file_name, content_type, size_bytes, sha256)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                object_id, owner_id, get_current_tenant_id(), project_id, category, object_key, file_name,
                content_type, size_bytes, sha256,
            ),
        )
        return dict(connection.execute(
            "SELECT * FROM stored_objects WHERE id = ?", (object_id,)
        ).fetchone())


def upsert_execution_log(
    *,
    owner_id: str,
    tenant_id: str,
    object_key: str,
    size_bytes: int,
    sha256: str,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO stored_objects
            (id, owner_id, tenant_id, category, object_key, file_name, content_type, size_bytes, sha256)
            VALUES (?, ?, ?, 'logs', ?, ?, 'application/x-ndjson', ?, ?)
            ON CONFLICT (object_key) DO UPDATE SET
                size_bytes = excluded.size_bytes,
                sha256 = excluded.sha256""",
            (
                f"log_{uuid.uuid4().hex}", owner_id, tenant_id, object_key,
                object_key.rsplit("/", 1)[-1], size_bytes, sha256,
            ),
        )


def list_objects(
    owner_id: str,
    category: str | None = None,
    project_id: str | None = None,
) -> list[dict]:
    with get_connection() as connection:
        if project_id and category:
            rows = connection.execute(
                """SELECT * FROM stored_objects
                WHERE tenant_id = ? AND project_id = ? AND category = ? ORDER BY created_at DESC""",
                (get_current_tenant_id(), project_id, category),
            ).fetchall()
        elif project_id:
            rows = connection.execute(
                "SELECT * FROM stored_objects WHERE tenant_id = ? AND project_id = ? ORDER BY created_at DESC",
                (get_current_tenant_id(), project_id),
            ).fetchall()
        elif category:
            rows = connection.execute(
                """SELECT * FROM stored_objects WHERE owner_id = ? AND tenant_id = ? AND category = ?
                ORDER BY created_at DESC""",
                (owner_id, get_current_tenant_id(), category),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM stored_objects WHERE owner_id = ? AND tenant_id = ? ORDER BY created_at DESC",
                (owner_id, get_current_tenant_id()),
            ).fetchall()
    return [dict(row) for row in rows]


def get_object(object_id: str, owner_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """SELECT so.* FROM stored_objects so
            WHERE so.id = ? AND so.tenant_id = ? AND (
                so.owner_id = ? OR EXISTS (
                    SELECT 1 FROM project_members pm
                    JOIN projects p ON p.id = pm.project_id
                    JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                    WHERE pm.project_id = so.project_id AND pm.user_id = ?
                      AND p.tenant_id = so.tenant_id
                )
            )""",
            (object_id, get_current_tenant_id(), owner_id, owner_id),
        ).fetchone()
    return dict(row) if row else None


def delete_object(object_id: str, owner_id: str) -> bool:
    with get_connection() as connection:
        result = connection.execute(
            """DELETE FROM stored_objects
            WHERE id = ? AND tenant_id = ? AND (
                owner_id = ? OR EXISTS (
                    SELECT 1 FROM project_members pm
                    JOIN projects p ON p.id = pm.project_id
                    JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
                    WHERE pm.project_id = stored_objects.project_id AND pm.user_id = ?
                      AND p.tenant_id = stored_objects.tenant_id
                )
            )""",
            (object_id, get_current_tenant_id(), owner_id, owner_id),
        )
    return result.rowcount == 1
