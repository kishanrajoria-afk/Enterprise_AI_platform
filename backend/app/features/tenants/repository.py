import uuid

from fastapi import HTTPException

from app.core.request_context import set_request_context
from app.db.database import get_connection


def list_user_tenants(user_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT t.id, t.name, t.external_id, tm.role, t.created_at
            FROM tenants t JOIN tenant_memberships tm ON tm.tenant_id = t.id
            WHERE tm.user_id = ? ORDER BY t.name""",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def create_personal_tenant(user_id: str, name: str) -> str:
    tenant_id = f"tenant_{uuid.uuid4().hex[:16]}"
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO tenants (id, name, created_by) VALUES (?, ?, ?)",
            (tenant_id, name[:120], user_id),
        )
        connection.execute(
            "INSERT INTO tenant_memberships (tenant_id, user_id, role) VALUES (?, ?, 'owner')",
            (tenant_id, user_id),
        )
    return tenant_id


def resolve_user_tenant(user_id: str, requested_tenant_id: str | None) -> dict:
    tenants = list_user_tenants(user_id)
    if requested_tenant_id:
        membership = next((item for item in tenants if item["id"] == requested_tenant_id), None)
        if membership is None:
            raise HTTPException(status_code=403, detail="You are not a member of this tenant")
        return membership
    if len(tenants) == 1:
        return tenants[0]
    if not tenants:
        raise HTTPException(status_code=403, detail="The user is not assigned to a tenant")
    raise HTTPException(
        status_code=400,
        detail="X-Tenant-ID is required when the user belongs to multiple tenants",
    )


def get_membership(tenant_id: str, user_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """SELECT tm.tenant_id, tm.user_id, tm.role, t.name, t.external_id
            FROM tenant_memberships tm JOIN tenants t ON t.id = tm.tenant_id
            WHERE tm.tenant_id = ? AND tm.user_id = ?""",
            (tenant_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def get_tenant_by_external_id(external_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id, name, external_id FROM tenants WHERE external_id = ?",
            (external_id,),
        ).fetchone()
    return dict(row) if row else None


def create_tenant(user_id: str, name: str, external_id: str | None) -> dict:
    tenant_id = f"tenant_{uuid.uuid4().hex[:16]}"
    set_request_context(actor_id=user_id, tenant_id=tenant_id)
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO tenants (id, name, external_id, created_by) VALUES (?, ?, ?, ?)",
            (tenant_id, name, external_id, user_id),
        )
        connection.execute(
            "INSERT INTO tenant_memberships (tenant_id, user_id, role) VALUES (?, ?, 'owner')",
            (tenant_id, user_id),
        )
    return next(
        tenant for tenant in list_user_tenants(user_id) if tenant["id"] == tenant_id
    )


def add_member(tenant_id: str, email: str, role: str) -> bool:
    with get_connection() as connection:
        user = connection.execute(
            "SELECT id FROM users WHERE email = ? AND is_active = 1",
            (email.lower(),),
        ).fetchone()
        if user is None:
            return False
        connection.execute(
            """INSERT INTO tenant_memberships (tenant_id, user_id, role)
            VALUES (?, ?, ?)
            ON CONFLICT (tenant_id, user_id) DO UPDATE SET role = excluded.role""",
            (tenant_id, user["id"], role),
        )
    return True


def list_members(tenant_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT u.id, u.email, u.name, tm.role, tm.created_at
            FROM tenant_memberships tm JOIN users u ON u.id = tm.user_id
            WHERE tm.tenant_id = ? ORDER BY u.name""",
            (tenant_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def remove_member(tenant_id: str, user_id: str) -> bool:
    with get_connection() as connection:
        result = connection.execute(
            "DELETE FROM tenant_memberships WHERE tenant_id = ? AND user_id = ? AND role != 'owner'",
            (tenant_id, user_id),
        )
    return result.rowcount == 1
