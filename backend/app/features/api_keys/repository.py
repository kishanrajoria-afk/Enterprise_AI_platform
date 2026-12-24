import json
import uuid

from app.core.security import api_key_prefix, generate_api_key, hash_api_key
from app.core.request_context import get_current_tenant_id
from app.db.database import get_connection


def _parse_datetime(value):
    if value is None:
        return None
    from datetime import datetime

    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


def _to_api_key(row, include_secret: str | None = None):
    result = {
        "id": row["id"],
        "name": row["name"],
        "key_prefix": row["key_prefix"],
        "scopes": json.loads(row["scopes"]),
        "is_active": bool(row["is_active"]),
        "expires_at": _parse_datetime(row["expires_at"]),
        "last_used_at": _parse_datetime(row["last_used_at"]),
        "created_at": _parse_datetime(row["created_at"]),
    }
    if include_secret:
        result["api_key"] = include_secret
    return result


def create_api_key(owner_user_id: str, data) -> dict:
    api_key = generate_api_key()
    key_id = f"key_{uuid.uuid4().hex[:12]}"
    expires_at = data.expires_at.isoformat() if data.expires_at else None
    scopes = json.dumps(data.scopes)
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        raise RuntimeError("Tenant context is required to create an API key")
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO api_keys
                (id, owner_user_id, tenant_id, name, key_prefix, key_hash, scopes, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                key_id,
                owner_user_id,
                tenant_id,
                data.name,
                api_key_prefix(api_key),
                hash_api_key(api_key),
                scopes,
                expires_at,
            ),
        )
        row = connection.execute(
            "SELECT * FROM api_keys WHERE id = ?", (key_id,)
        ).fetchone()
    return _to_api_key(row, api_key)


def list_api_keys(owner_user_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM api_keys WHERE owner_user_id = ? AND tenant_id = ? ORDER BY created_at DESC",
            (owner_user_id, get_current_tenant_id()),
        ).fetchall()
    return [_to_api_key(row) for row in rows]


def revoke_api_key(owner_user_id: str, key_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "UPDATE api_keys SET is_active = 0 WHERE id = ? AND owner_user_id = ? AND tenant_id = ?",
            (key_id, owner_user_id, get_current_tenant_id()),
        )
    return cursor.rowcount > 0


def get_active_api_key(api_key: str):
    key_hash = hash_api_key(api_key)
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM api_keys
            WHERE key_hash = ? AND is_active = 1
            """,
            (key_hash,),
        ).fetchone()
        if row is None:
            return None
        if row["expires_at"]:
            from datetime import datetime

            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at.tzinfo is not None:
                from datetime import timezone

                expires_at = expires_at.astimezone(timezone.utc).replace(tzinfo=None)
            if expires_at <= datetime.utcnow():
                return None
        connection.execute(
            "UPDATE api_keys SET last_used_at = CURRENT_TIMESTAMP WHERE id = ?",
            (row["id"],),
        )
        return {
            "owner_user_id": row["owner_user_id"],
            "scopes": json.loads(row["scopes"]),
            "tenant_id": row["tenant_id"],
        }
