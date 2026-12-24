import hashlib
import hmac
import uuid

from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.database import get_connection
from app.features.webhooks.service import signature
from app.main import app


def _register_and_login(client: TestClient, *, cookie_mode: bool = True):
    email = f"security_{uuid.uuid4().hex[:12]}@example.com"
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": "Security Test", "password": "strong-password"},
    )
    assert registered.status_code == 201
    headers = {"X-Session-Mode": "cookie"} if cookie_mode else {}
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
        headers=headers,
    )
    assert login.status_code == 200
    return email, login


def test_cookie_sessions_require_csrf_and_rotate_refresh_tokens():
    client = TestClient(app)
    _, login = _register_and_login(client)
    payload = login.json()
    assert payload["token_type"] == "cookie"
    assert "access_token" not in payload
    assert client.cookies.get("access_token")
    assert client.cookies.get("refresh_token")
    assert client.cookies.get("csrf_token")
    assert "httponly" in login.headers.get("set-cookie", "").lower()

    denied = client.post("/api/v1/auth/logout")
    assert denied.status_code == 403

    csrf = client.cookies.get("csrf_token")
    old_refresh_token = client.cookies.get("refresh_token")
    refresh = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": csrf},
    )
    assert refresh.status_code == 200
    assert "access_token" not in refresh.json()
    new_refresh_token = client.cookies.get("refresh_token")
    assert new_refresh_token != old_refresh_token

    client.cookies.set("refresh_token", old_refresh_token, path="/api/v1/auth")
    replay = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": csrf},
    )
    assert replay.status_code == 401


def test_email_mfa_issues_one_time_code_and_audits_login(monkeypatch):
    client = TestClient(app)
    email, _ = _register_and_login(client, cookie_mode=False)
    with get_connection() as connection:
        connection.execute("UPDATE users SET mfa_enabled = 1 WHERE email = ?", (email,))

    delivered_codes = []
    monkeypatch.setattr(
        "app.features.auth.routes.send_email_otp",
        lambda recipient, code: delivered_codes.append((recipient, code)),
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
        headers={"X-Session-Mode": "cookie"},
    )
    assert login.status_code == 200
    assert login.json()["mfa_required"] is True
    assert "code" not in login.json()
    assert delivered_codes[0][0] == email

    verified = client.post(
        "/api/v1/auth/login/mfa",
        json={"challenge": login.json()["challenge"], "code": delivered_codes[0][1]},
        headers={"X-Session-Mode": "cookie"},
    )
    assert verified.status_code == 200
    assert verified.json()["token_type"] == "cookie"
    assert "access_token" not in verified.json()
    assert client.get("/api/v1/auth/me").status_code == 200

    audit = client.get("/api/v1/audit-logs/security")
    assert audit.status_code == 200
    assert any(event["action"] == "auth.login_mfa" for event in audit.json())


def test_tenant_bound_session_rejects_cross_tenant_header():
    client = TestClient(app)
    email, login = _register_and_login(client, cookie_mode=False)
    bearer = {"Authorization": f"Bearer {login.json()['access_token']}"}
    new_tenant = client.post(
        "/api/v1/tenants",
        json={"name": "Second tenant"},
        headers=bearer,
    )
    assert new_tenant.status_code == 201
    tenant_id = new_tenant.json()["id"]

    rejected = client.get(
        "/api/v1/projects",
        headers={**bearer, "X-Tenant-ID": tenant_id},
    )
    assert rejected.status_code == 403

    second_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
        headers={"X-Tenant-ID": tenant_id},
    )
    assert second_login.status_code == 200
    assert second_login.json()["user"]["active_tenant_id"] == tenant_id


def test_webhook_signatures_bind_timestamp_and_raw_body():
    secret = "test-signing-secret"
    timestamp = "1700000000"
    body = b'{"type":"execution.succeeded"}'
    expected = "sha256=" + hmac.new(
        secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256
    ).hexdigest()

    assert signature(secret, timestamp, body) == expected
    assert signature(secret, timestamp, body + b" ") != expected


def test_webhook_secrets_are_returned_once_and_rotatable(monkeypatch):
    client = TestClient(app)
    _, login = _register_and_login(client)
    monkeypatch.setattr(settings, "webhook_allowed_hosts", ["hooks.example.com"])
    monkeypatch.setattr(
        "app.features.webhooks.service.socket.getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ],
    )
    csrf = client.cookies.get("csrf_token")
    headers = {"X-CSRF-Token": csrf}
    created = client.post(
        "/api/v1/webhooks",
        json={
            "url": "https://hooks.example.com/events",
            "event_types": ["execution.succeeded"],
        },
        headers=headers,
    )
    assert created.status_code == 201
    first_secret = created.json()["signing_secret"]

    listed = client.get("/api/v1/webhooks")
    assert listed.status_code == 200
    assert "signing_secret" not in listed.json()[0]
    assert "secret_ciphertext" not in listed.json()[0]

    rotated = client.post(
        f"/api/v1/webhooks/{created.json()['id']}/rotate-secret",
        headers=headers,
    )
    assert rotated.status_code == 200
    assert rotated.json()["signing_secret"] != first_secret
