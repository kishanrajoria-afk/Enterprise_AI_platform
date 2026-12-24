import uuid

from app.db.database import get_connection
from app.core.audit import record_security_event
from app.core.request_context import set_request_context
from app.features.auth.schemas import UserResponse, UserRole


def _to_user(row) -> UserResponse:
    return UserResponse(
        id=row["id"],
        email=row["email"],
        name=row["name"],
        role=UserRole(row["role"]),
        is_active=bool(row["is_active"]),
        mfa_enabled=bool(row["mfa_enabled"]),
    )


def get_user_by_email(email: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE email = ?", (email.lower(),)
        ).fetchone()
    return row


def get_user_by_id(user_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return _to_user(row) if row else None


def get_user_count() -> int:
    with get_connection() as connection:
        row = connection.execute("SELECT COUNT(*) AS count FROM users").fetchone()
    return int(row["count"])


def create_user(email: str, name: str, password_hash: str, role: str) -> UserResponse:
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    tenant_id = f"tenant_{uuid.uuid4().hex[:16]}"
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO users (id, email, name, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, email.lower(), name, password_hash, role),
        )
        connection.execute(
            "INSERT INTO tenants (id, name, created_by) VALUES (?, ?, ?)",
            (tenant_id, f"{name}'s workspace"[:120], user_id),
        )
        set_request_context(actor_id=user_id, tenant_id=tenant_id)
        connection.execute(
            "INSERT INTO tenant_memberships (tenant_id, user_id, role) VALUES (?, ?, 'owner')",
            (tenant_id, user_id),
        )
    record_security_event(
        action="create",
        target_type="users",
        actor_id=user_id,
        tenant_id=tenant_id,
    )
    return get_user_by_id(user_id)
