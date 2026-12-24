import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_connection

client = TestClient(app)


@pytest.fixture
def member_headers():
    email = f"domain_member_{uuid.uuid4().hex[:8]}@example.com"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "name": "Domain Member",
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
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.parametrize(
    ("path", "scope"),
    [
        ("agents", "agents"),
        ("llm-configurations", "llm"),
        ("workflows", "workflows"),
        ("knowledge-bases", "knowledge_bases"),
        ("datasources", "datasources"),
        ("datasinks", "datasinks"),
        ("datasets", "datasets"),
        ("feature-stores", "feature_stores"),
        ("experiments", "experiments"),
        ("models", "models"),
        ("deployments", "deployments"),
        ("servings", "servings"),
        ("openapi-registry", "openapi"),
        ("mcp-registry", "mcp"),
        ("identity-registry", "identity"),
        ("function-registry", "functions"),
        ("notifications", "notifications"),
        ("audit-logs", "audit_logs"),
        ("metrics", "metrics"),
    ],
)
def test_domain_route_supports_crud(member_headers, path, scope):
    list_response = client.get(f"/api/v1/{path}", headers=member_headers)
    assert list_response.status_code == 200

    create_response = client.post(
        f"/api/v1/{path}",
        json={
            "name": f"{path}_{uuid.uuid4().hex[:8]}",
            "description": "Separated domain resource",
            "data": {"scope": scope},
        },
        headers=member_headers,
    )
    assert create_response.status_code == 201

    resource = create_response.json()
    get_response = client.get(
        f"/api/v1/{path}/{resource['id']}",
        headers=member_headers,
    )
    assert get_response.status_code == 200
