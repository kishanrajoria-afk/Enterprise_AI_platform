import json
import uuid

from app.core.request_context import get_current_tenant_id
from app.db.database import get_connection


def create_webhook(owner_id: str, url: str, ciphertext: str, event_types: list[str]) -> dict:
    webhook_id = f"wh_{uuid.uuid4().hex}"
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO webhook_endpoints
            (id, tenant_id, owner_id, url, secret_ciphertext, event_types_json)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                webhook_id,
                get_current_tenant_id(),
                owner_id,
                url,
                ciphertext,
                json.dumps(event_types),
            ),
        )
        row = connection.execute(
            """SELECT * FROM webhook_endpoints
            WHERE id = ? AND tenant_id = ? AND owner_id = ?""",
            (webhook_id, get_current_tenant_id(), owner_id),
        ).fetchone()
    return dict(row)


def list_webhooks(owner_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT * FROM webhook_endpoints
            WHERE tenant_id = ? AND owner_id = ? ORDER BY created_at DESC""",
            (get_current_tenant_id(), owner_id),
        ).fetchall()
    return [dict(row) for row in rows]


def get_webhook(webhook_id: str, owner_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """SELECT * FROM webhook_endpoints
            WHERE id = ? AND tenant_id = ? AND owner_id = ?""",
            (webhook_id, get_current_tenant_id(), owner_id),
        ).fetchone()
    return dict(row) if row else None


def rotate_secret(webhook_id: str, owner_id: str, ciphertext: str) -> bool:
    with get_connection() as connection:
        result = connection.execute(
            """UPDATE webhook_endpoints SET secret_ciphertext = ?
            WHERE id = ? AND tenant_id = ? AND owner_id = ?""",
            (ciphertext, webhook_id, get_current_tenant_id(), owner_id),
        )
    return result.rowcount == 1


def delete_webhook(webhook_id: str, owner_id: str) -> bool:
    with get_connection() as connection:
        result = connection.execute(
            """DELETE FROM webhook_endpoints
            WHERE id = ? AND tenant_id = ? AND owner_id = ?""",
            (webhook_id, get_current_tenant_id(), owner_id),
        )
    return result.rowcount == 1


def list_subscribers(tenant_id: str, event_type: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT * FROM webhook_endpoints
            WHERE tenant_id = ? AND is_active = 1""",
            (tenant_id,),
        ).fetchall()
    return [
        dict(row)
        for row in rows
        if event_type in json.loads(row["event_types_json"])
    ]
