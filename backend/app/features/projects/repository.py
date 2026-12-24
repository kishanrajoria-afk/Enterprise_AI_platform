import json
import uuid

from app.db.database import get_connection
from app.core.request_context import get_current_tenant_id
from app.features.projects.schemas import Project


def _to_project(row) -> Project:
    return Project(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        owner=row["owner"],
        tags=json.loads(row["tags"]),
        accent=row["accent"],
        updatedLabel=row["updated_label"],
    )


def list_projects(user_id: str) -> list[Project]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT p.*
            FROM projects p
            JOIN project_members pm ON pm.project_id = p.id
            WHERE pm.user_id = ? AND p.tenant_id = ?
            ORDER BY p.name
            """,
            (user_id, get_current_tenant_id()),
        ).fetchall()
    return [_to_project(row) for row in rows]


def get_project(project_id: str) -> Project | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM projects WHERE id = ? AND tenant_id = ?",
            (project_id, get_current_tenant_id()),
        ).fetchone()
    return _to_project(row) if row else None


def get_project_member_role(project_id: str, user_id: str) -> str | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT pm.role FROM project_members pm
            JOIN projects p ON p.id = pm.project_id
            JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
            WHERE pm.project_id = ? AND pm.user_id = ? AND p.tenant_id = ?
            """,
            (project_id, user_id, get_current_tenant_id()),
        ).fetchone()
    return row["role"] if row else None


def get_project_members(project_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT u.id, u.email, u.name, pm.role
            FROM project_members pm
            JOIN users u ON u.id = pm.user_id
            JOIN projects p ON p.id = pm.project_id
            JOIN tenant_memberships tm ON tm.tenant_id = p.tenant_id AND tm.user_id = pm.user_id
            WHERE pm.project_id = ? AND p.tenant_id = ?
            ORDER BY u.name
            """,
            (project_id, get_current_tenant_id()),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "email": row["email"],
            "name": row["name"],
            "role": row["role"],
        }
        for row in rows
    ]


def create_project(data, owner_id: str, owner_name: str) -> Project:
    project_id = f"proj_{uuid.uuid4().hex[:10]}"
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required to create a project")
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO projects
                (id, name, description, owner, owner_id, tenant_id, tags, accent, updated_label)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                data.name,
                data.description,
                owner_name,
                owner_id,
                tenant_id,
                json.dumps(data.tags),
                data.accent,
                "Just now",
            ),
        )
        connection.execute(
            """
            INSERT INTO project_members (project_id, user_id, role)
            VALUES (?, ?, 'owner')
            """,
            (project_id, owner_id),
        )
    return get_project(project_id)


def update_project(project_id: str, data) -> Project | None:
    fields = []
    values = []
    for column, value in (
        ("name", data.name),
        ("description", data.description),
        ("owner", data.owner),
        ("tags", json.dumps(data.tags) if data.tags is not None else None),
        ("accent", data.accent),
    ):
        if value is not None:
            fields.append(f"{column} = ?")
            values.append(value)
    if not fields:
        return get_project(project_id)
    values.extend([project_id, get_current_tenant_id()])
    with get_connection() as connection:
        connection.execute(
            f"UPDATE projects SET {', '.join(fields)} WHERE id = ? AND tenant_id = ?",
            tuple(values),
        )
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM projects WHERE id = ? AND tenant_id = ?",
            (project_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0


def add_project_member(project_id: str, user_id: str, role: str) -> bool:
    with get_connection() as connection:
        member = connection.execute(
            """SELECT 1 FROM projects p JOIN tenant_memberships tm
            ON tm.tenant_id = p.tenant_id
            WHERE p.id = ? AND p.tenant_id = ? AND tm.user_id = ?""",
            (project_id, get_current_tenant_id(), user_id),
        ).fetchone()
        if member is None:
            return False
        cursor = connection.execute(
            """
            INSERT OR REPLACE INTO project_members (project_id, user_id, role)
            VALUES (?, ?, ?)
            """,
            (project_id, user_id, role),
        )
    return cursor.rowcount > 0


def update_project_member(project_id: str, user_id: str, role: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE project_members SET role = ?
            WHERE project_id = ? AND user_id = ?
              AND EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.tenant_id = ?)
            """,
            (role, project_id, user_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0


def remove_project_member(project_id: str, user_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            """DELETE FROM project_members WHERE project_id = ? AND user_id = ?
            AND EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.tenant_id = ?)""",
            (project_id, user_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0
