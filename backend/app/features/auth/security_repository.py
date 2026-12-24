import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.db.database import get_connection


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stored_secret(value: str) -> str:
    return hmac.new(
        settings.api_key_pepper.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_session(
    user_id: str,
    tenant_id: str,
    user_agent: str | None,
) -> tuple[dict, str]:
    session_id = f"sess_{uuid.uuid4().hex}"
    secret = secrets.token_urlsafe(48)
    refresh_token = f"{session_id}.{secret}"
    expires_at = _now() + timedelta(days=settings.session_ttl_days)
    now = _now().isoformat()
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO user_sessions
            (id, user_id, tenant_id, token_hash, expires_at, last_used_at, user_agent)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                user_id,
                tenant_id,
                _stored_secret(secret),
                expires_at.isoformat(),
                now,
                (user_agent or "")[:512] or None,
            ),
        )
    return {
        "id": session_id,
        "tenant_id": tenant_id,
        "expires_at": expires_at.isoformat(),
    }, refresh_token


def get_session(session_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM user_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
    return dict(row) if row else None


def validate_session(session_id: str, user_id: str, tenant_id: str) -> bool:
    session = get_session(session_id)
    if not session or session["user_id"] != user_id or session["tenant_id"] != tenant_id:
        return False
    if session["revoked_at"] or datetime.fromisoformat(session["expires_at"]) <= _now():
        return False
    last_used = datetime.fromisoformat(session["last_used_at"])
    if last_used.tzinfo is None:
        last_used = last_used.replace(tzinfo=timezone.utc)
    if last_used <= _now() - timedelta(minutes=5):
        with get_connection() as connection:
            connection.execute(
                """UPDATE user_sessions SET last_used_at = ?
                WHERE id = ? AND revoked_at IS NULL""",
                (_now().isoformat(), session_id),
            )
    return True


def rotate_refresh_token(refresh_token: str) -> tuple[dict, str] | None:
    session_id, separator, secret = refresh_token.partition(".")
    if not separator or not session_id.startswith("sess_") or not secret:
        return None
    session = get_session(session_id)
    if not session:
        return None
    if session["revoked_at"] or datetime.fromisoformat(session["expires_at"]) <= _now():
        return None
    expected = session["token_hash"]
    actual = _stored_secret(secret)
    if not hmac.compare_digest(expected, actual):
        revoke_session(session_id, session["user_id"])
        return None

    next_secret = secrets.token_urlsafe(48)
    next_token = f"{session_id}.{next_secret}"
    expires_at = _now() + timedelta(days=settings.session_ttl_days)
    with get_connection() as connection:
        result = connection.execute(
            """UPDATE user_sessions SET token_hash = ?, expires_at = ?, last_used_at = ?
            WHERE id = ? AND token_hash = ? AND revoked_at IS NULL""",
            (
                _stored_secret(next_secret),
                expires_at.isoformat(),
                _now().isoformat(),
                session_id,
                expected,
            ),
        )
    if result.rowcount != 1:
        return None
    session.update({"expires_at": expires_at.isoformat(), "token_hash": None})
    return session, next_token


def revoke_session(session_id: str, user_id: str, tenant_id: str | None = None) -> bool:
    with get_connection() as connection:
        if tenant_id:
            result = connection.execute(
                """UPDATE user_sessions SET revoked_at = ?
                WHERE id = ? AND user_id = ? AND tenant_id = ? AND revoked_at IS NULL""",
                (_now().isoformat(), session_id, user_id, tenant_id),
            )
        else:
            result = connection.execute(
                """UPDATE user_sessions SET revoked_at = ?
                WHERE id = ? AND user_id = ? AND revoked_at IS NULL""",
                (_now().isoformat(), session_id, user_id),
            )
    return result.rowcount == 1


def list_sessions(user_id: str, tenant_id: str) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, tenant_id, expires_at, last_used_at, revoked_at, user_agent, created_at
            FROM user_sessions WHERE user_id = ? AND tenant_id = ?
            ORDER BY created_at DESC""",
            (user_id, tenant_id),
        ).fetchall()
    return [dict(row) for row in rows]


def create_login_challenge(
    user_id: str,
    tenant_id: str,
    code: str,
    purpose: str,
) -> str:
    challenge = secrets.token_urlsafe(32)
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO login_challenges
            (id, user_id, tenant_id, challenge_hash, code_hash, purpose, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                f"chl_{uuid.uuid4().hex}",
                user_id,
                tenant_id,
                _stored_secret(challenge),
                _stored_secret(code),
                purpose,
                (_now() + timedelta(minutes=10)).isoformat(),
            ),
        )
    return challenge


def verify_login_challenge(challenge: str, code: str, purpose: str) -> dict | None:
    challenge_hash = _stored_secret(challenge)
    with get_connection() as connection:
        row = connection.execute(
            """SELECT * FROM login_challenges
            WHERE challenge_hash = ? AND purpose = ? AND consumed_at IS NULL""",
            (challenge_hash, purpose),
        ).fetchone()
        if row is None:
            return None
        record = dict(row)
        if record["attempts"] >= 5 or datetime.fromisoformat(record["expires_at"]) <= _now():
            return None
        updated = connection.execute(
            """UPDATE login_challenges SET attempts = attempts + 1
            WHERE id = ? AND attempts < 5 AND consumed_at IS NULL""",
            (record["id"],),
        )
        if updated.rowcount != 1:
            return None
        if not hmac.compare_digest(record["code_hash"], _stored_secret(code)):
            return None
        consumed = connection.execute(
            """UPDATE login_challenges SET consumed_at = ?
            WHERE id = ? AND consumed_at IS NULL""",
            (_now().isoformat(), record["id"]),
        )
        if consumed.rowcount != 1:
            return None
    return record


def set_mfa_enabled(user_id: str, enabled: bool) -> None:
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET mfa_enabled = ? WHERE id = ?",
            (enabled, user_id),
        )


def link_external_identity(user_id: str, issuer: str, subject: str) -> None:
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO external_identities (id, user_id, issuer, subject)
            VALUES (?, ?, ?, ?) ON CONFLICT (issuer, subject) DO NOTHING""",
            (f"ext_{uuid.uuid4().hex}", user_id, issuer, subject),
        )


def get_user_for_external_identity(issuer: str, subject: str):
    with get_connection() as connection:
        return connection.execute(
            """SELECT u.* FROM users u JOIN external_identities ei ON ei.user_id = u.id
            WHERE ei.issuer = ? AND ei.subject = ? AND u.is_active = 1""",
            (issuer, subject),
        ).fetchone()


def update_audit_status(request_id: str, status_code: int) -> None:
    with get_connection() as connection:
        connection.execute(
            "UPDATE security_audit_events SET status_code = ? WHERE request_id = ?",
            (status_code, request_id),
        )
