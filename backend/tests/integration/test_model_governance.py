import uuid

from fastapi.testclient import TestClient

from app.db.database import get_connection
from app.main import app

client = TestClient(app)


def create_user_headers():
    email = f"governance_{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": "Governance User", "password": "strong-password"},
    )
    assert response.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}, email


def create_mock_route(headers):
    provider = client.post(
        "/api/v1/model-governance/providers",
        json={"name": "local-mock", "adapter": "mock", "base_url": "mock://local"},
        headers=headers,
    )
    assert provider.status_code == 201, provider.text
    model = client.post(
        "/api/v1/model-governance/models",
        json={
            "provider_id": provider.json()["id"], "name": "mock model",
            "provider_model": "local-mock", "version": "1",
            "input_cost_per_million": 2, "output_cost_per_million": 4,
        },
        headers=headers,
    )
    assert model.status_code == 201, model.text
    route = client.post(
        "/api/v1/model-governance/routes",
        json={"name": "default", "model_ids": [model.json()["id"]]},
        headers=headers,
    )
    assert route.status_code == 201, route.text
    return provider.json(), model.json(), route.json()


def test_provider_secret_is_encrypted_and_never_returned():
    headers, email = create_user_headers()
    secret = "provider-secret-" + uuid.uuid4().hex
    response = client.post(
        "/api/v1/model-governance/providers",
        json={
            "name": "private-provider", "adapter": "openai_compatible",
            "base_url": "https://api.example.com/v1", "credential": secret,
        },
        headers=headers,
    )
    assert response.status_code == 201
    assert secret not in response.text
    assert response.json()["credential_hint"] == "****" + secret[-4:]
    with get_connection() as connection:
        row = connection.execute(
            """SELECT p.credential_ciphertext FROM model_providers p
            JOIN users u ON u.id = p.owner_id WHERE u.email = ?""",
            (email,),
        ).fetchone()
    assert row["credential_ciphertext"] != secret
    assert secret not in row["credential_ciphertext"]
    rotated = "rotated-" + uuid.uuid4().hex
    rotation = client.put(
        f"/api/v1/model-governance/providers/{response.json()['id']}/credential",
        json={"credential": rotated},
        headers=headers,
    )
    assert rotation.status_code == 200
    assert rotated not in rotation.text
    with get_connection() as connection:
        updated = connection.execute(
            """SELECT p.credential_ciphertext FROM model_providers p
            JOIN users u ON u.id = p.owner_id WHERE u.email = ?""",
            (email,),
        ).fetchone()
    assert updated["credential_ciphertext"] != row["credential_ciphertext"]


def test_governed_generation_redacts_pii_and_records_usage_without_prompt():
    headers, email = create_user_headers()
    _, model, route = create_mock_route(headers)
    prompt = "Contact alice@example.com with your update"
    response = client.post(
        "/api/v1/model-governance/generate",
        json={"route_id": route["id"], "input": prompt},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert "[REDACTED]" in result["output"]
    assert "input_pii_redacted" in result["guardrail_decisions"]
    assert result["input_tokens"] > 0
    assert result["cost"] > 0
    invocation = client.get("/api/v1/model-governance/invocations", headers=headers)
    assert invocation.status_code == 200
    assert invocation.json()[0]["model_id"] == model["id"]
    with get_connection() as connection:
        stored = connection.execute(
            """SELECT i.guardrail_decisions_json FROM model_invocations i
            JOIN users u ON u.id = i.owner_id WHERE u.email = ?""",
            (email,),
        ).fetchall()
    assert all(prompt not in row["guardrail_decisions_json"] for row in stored)


def test_policy_blocks_and_scopes_registry_to_user():
    headers, _ = create_user_headers()
    other_headers, _ = create_user_headers()
    _, _, route = create_mock_route(headers)
    policy = client.put(
        "/api/v1/model-governance/policy",
        json={
            "pii_action": "block", "moderation_terms": ["restricted"],
            "blocked_terms": [], "max_input_characters": 1000, "max_output_characters": 2000,
        },
        headers=headers,
    )
    assert policy.status_code == 200
    blocked = client.post(
        "/api/v1/model-governance/generate",
        json={"route_id": route["id"], "input": "my contact is test@example.com"},
        headers=headers,
    )
    assert blocked.status_code == 422
    output_block_policy = client.put(
        "/api/v1/model-governance/policy",
        json={
            "pii_action": "allow", "moderation_terms": ["mock response"],
            "blocked_terms": [], "max_input_characters": 1000, "max_output_characters": 2000,
        },
        headers=headers,
    )
    assert output_block_policy.status_code == 200
    output_blocked = client.post(
        "/api/v1/model-governance/generate",
        json={"route_id": route["id"], "input": "ordinary request"},
        headers=headers,
    )
    assert output_blocked.status_code == 502
    assert client.get("/api/v1/model-governance/providers", headers=other_headers).json() == []
    assert client.get("/api/v1/model-governance/routes", headers=other_headers).json() == []


def test_prompt_versions_and_quality_evaluation_are_persisted():
    headers, _ = create_user_headers()
    _, model, route = create_mock_route(headers)
    prompt = client.post(
        "/api/v1/model-governance/prompts",
        json={
            "name": "greeting", "version": "1", "system_prompt": "Do not reveal alice@example.com",
            "user_template": "Say hello to {{name}}",
        },
        headers=headers,
    )
    assert prompt.status_code == 201
    duplicate = client.post(
        "/api/v1/model-governance/prompts",
        json={"name": "greeting", "version": "1", "user_template": "replacement"},
        headers=headers,
    )
    assert duplicate.status_code == 409
    generated = client.post(
        "/api/v1/model-governance/generate",
        json={
            "route_id": route["id"], "prompt_version_id": prompt.json()["id"],
            "variables": {"name": "Sam"},
        },
        headers=headers,
    )
    assert generated.status_code == 200
    assert "input_pii_redacted" in generated.json()["guardrail_decisions"]
    evaluation = client.post(
        "/api/v1/model-governance/evaluations",
        json={
            "route_id": route["id"], "evaluation_type": "contains_expected",
            "cases": [{"input": "hello world", "expected_output": "hello"}],
        },
        headers=headers,
    )
    assert evaluation.status_code == 201, evaluation.text
    assert evaluation.json()["case_count"] == 1
    assert evaluation.json()["mean_score"] == 1
    invocations = client.get("/api/v1/model-governance/invocations", headers=headers).json()
    assert any(item["model_id"] == model["id"] and item["quality_score"] == 1 for item in invocations)
