from fastapi.testclient import TestClient
import uuid

from app.core.observability import (
    JsonLogFormatter,
    extract_trace_context,
    get_tracer,
    inject_trace_context,
)
from app.core.request_context import request_context_scope
from app.main import app
from app.db.database import get_connection
import json
import logging

client = TestClient(app)


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_probes_and_prometheus_metrics():
    with TestClient(app) as probe_client:
        assert probe_client.get("/api/v1/health/live").json()["status"] == "alive"
        assert probe_client.get("/api/v1/health/startup").json()["status"] == "started"
        assert probe_client.get("/api/v1/health/ready").json()["status"] == "ready"
        assert probe_client.get("/api/v1/health/live").headers["x-request-id"]
        assert probe_client.get("/api/v1/health/live").headers["x-trace-id"]

        metrics = probe_client.get("/metrics")
        assert metrics.status_code == 200
        assert "jkaiverse_http_requests_total" in metrics.text
        assert metrics.headers["content-type"].startswith("text/plain; version=0.0.4")


def test_json_logs_and_trace_context_are_correlated():
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "request handled", (), None)
    with request_context_scope(request_id="request-test"):
        entry = json.loads(JsonLogFormatter().format(record))
        assert entry["request_id"] == "request-test"

        tracer = get_tracer(__name__)
        with tracer.start_as_current_span("request-parent") as parent:
            carrier = inject_trace_context()
        with tracer.start_as_current_span(
            "workflow-child",
            context=extract_trace_context(carrier),
        ) as child:
            assert child.get_span_context().trace_id == parent.get_span_context().trace_id


def test_create_and_get_project():
    project_name = f"test_project_{uuid.uuid4().hex[:8]}"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": "member@example.com",
            "name": "Platform Member",
            "password": "strong-password",
        },
    )
    assert register.status_code in (201, 409)

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "member@example.com",
            "password": "strong-password",
        },
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    unauthorized = client.post("/api/v1/projects", json={"name": "blocked_project"})
    assert unauthorized.status_code == 401

    response = client.post(
        "/api/v1/projects",
        json={
            "name": project_name,
            "description": "Backend test project",
            "tags": ["AI"],
        },
        headers=headers,
    )
    assert response.status_code == 201
    project = response.json()
    assert project["name"] == project_name

    response = client.get(f"/api/v1/projects/{project['id']}", headers=headers)
    assert response.status_code == 200


def test_viewer_cannot_create_project():
    email = f"viewer_{uuid.uuid4().hex[:8]}@example.com"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "name": "Platform Viewer",
            "password": "strong-password",
        },
    )
    assert register.status_code == 201
    with get_connection() as connection:
        connection.execute(
            "UPDATE tenant_memberships SET role = 'viewer' WHERE user_id = ?",
            (register.json()["id"],),
        )

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.post(
        "/api/v1/projects",
        json={"name": f"forbidden_{uuid.uuid4().hex[:8]}"},
        headers=headers,
    )
    assert response.status_code == 403


def test_project_membership_is_scoped():
    owner_email = f"project_owner_{uuid.uuid4().hex[:8]}@example.com"
    member_email = f"project_member_{uuid.uuid4().hex[:8]}@example.com"

    owner_register = client.post(
        "/api/v1/auth/register",
        json={
            "email": owner_email,
            "name": "Project Owner",
            "password": "strong-password",
        },
    )
    assert owner_register.status_code == 201

    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET role = 'member' WHERE email = ?",
            (owner_email,),
        )

    owner_login = client.post(
        "/api/v1/auth/login",
        json={"email": owner_email, "password": "strong-password"},
    )
    assert owner_login.status_code == 200
    owner_headers = {
        "Authorization": f"Bearer {owner_login.json()['access_token']}"
    }

    project_name = f"private_project_{uuid.uuid4().hex[:8]}"
    project_response = client.post(
        "/api/v1/projects",
        json={"name": project_name, "description": "Private project"},
        headers=owner_headers,
    )
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]

    member_register = client.post(
        "/api/v1/auth/register",
        json={
            "email": member_email,
            "name": "Project Member",
            "password": "strong-password",
        },
    )
    assert member_register.status_code == 201
    member_id = member_register.json()["id"]
    owner_tenants = client.get("/api/v1/tenants", headers=owner_headers)
    assert owner_tenants.status_code == 200
    tenant_id = owner_tenants.json()[0]["id"]
    tenant_invite = client.post(
        f"/api/v1/tenants/{tenant_id}/members",
        json={"email": member_email, "role": "member"},
        headers=owner_headers,
    )
    assert tenant_invite.status_code == 204

    member_login = client.post(
        "/api/v1/auth/login",
        json={"email": member_email, "password": "strong-password"},
        headers={"X-Tenant-ID": tenant_id},
    )
    assert member_login.status_code == 200
    member_headers = {
        "Authorization": f"Bearer {member_login.json()['access_token']}"
    }

    assert client.get(
        f"/api/v1/projects/{project_id}",
        headers=member_headers,
    ).status_code == 403

    add_member = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"user_id": member_id, "role": "member"},
        headers=owner_headers,
    )
    assert add_member.status_code == 201

    assert client.get(
        f"/api/v1/projects/{project_id}",
        headers=member_headers,
    ).status_code == 200

    remove_member = client.delete(
        f"/api/v1/projects/{project_id}/members/{member_id}",
        headers=owner_headers,
    )
    assert remove_member.status_code == 204

    assert client.get(
        f"/api/v1/projects/{project_id}",
        headers=member_headers,
    ).status_code == 403


def test_api_key_service_authentication():
    email = f"service_owner_{uuid.uuid4().hex[:8]}@example.com"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "name": "Service Owner",
            "password": "strong-password",
        },
    )
    assert register.status_code == 201

    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET role = 'member' WHERE email = ?",
            (email,),
        )

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    created = client.post(
        "/api/v1/api-keys",
        json={
            "name": f"service_{uuid.uuid4().hex[:8]}",
            "scopes": ["projects:read", "projects:write"],
        },
        headers=headers,
    )
    assert created.status_code == 201
    key = created.json()["api_key"]
    key_id = created.json()["id"]

    project_name = f"api_key_project_{uuid.uuid4().hex[:8]}"
    project_response = client.post(
        "/api/v1/projects",
        json={"name": project_name},
        headers={"X-API-Key": key},
    )
    assert project_response.status_code == 201

    project_response = client.post(
        "/api/v1/projects",
        json={"name": f"{project_name}_bearer"},
        headers={"Authorization": f"Bearer {key}"},
    )
    assert project_response.status_code == 201

    revoked = client.delete(
        f"/api/v1/api-keys/{key_id}",
        headers=headers,
    )
    assert revoked.status_code == 204

    assert client.get(
        "/api/v1/projects",
        headers={"X-API-Key": key},
    ).status_code == 401
