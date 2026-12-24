import uuid
import time

from fastapi.testclient import TestClient

from app.db.database import get_connection
from app.features.executions.service import run_next_execution
from app.main import app

client = TestClient(app)


def run_until_status(headers, execution_id, statuses):
    for _ in range(150):
        response = client.get(f"/api/v1/executions/{execution_id}", headers=headers)
        if response.json()["status"] in statuses:
            return response.json()
        run_next_execution("test-worker")
        time.sleep(0.02)
    raise AssertionError(f"Execution did not reach one of these states: {statuses}")


def create_member(test_client=client):
    email = f"engine_{uuid.uuid4().hex[:8]}@example.com"
    response = test_client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": "Engine User", "password": "strong-password"},
    )
    assert response.status_code == 201
    with get_connection() as connection:
        connection.execute("UPDATE users SET role = 'member' WHERE email = ?", (email,))
    login = test_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "strong-password"},
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_versioned_workflow_runs_and_persists_history():
    headers = create_member()
    workflow = client.post(
        "/api/v1/workflows",
        json={"name": f"versioned_{uuid.uuid4().hex[:6]}", "description": "test"},
        headers=headers,
    )
    assert workflow.status_code == 201
    workflow_id = workflow.json()["id"]

    version = client.post(
        f"/api/v1/workflows/{workflow_id}/versions",
        json={
            "version": "1.0.0",
            "steps": [
                {"name": "echo_input", "tool": "echo", "input": {"payload": "$input"}},
                {"name": "format_result", "tool": "set_value", "input": {"key": "done", "value": True}},
            ],
        },
        headers=headers,
    )
    assert version.status_code == 201

    idempotency_key = f"once_{uuid.uuid4().hex[:8]}"
    execution_response = client.post(
        f"/api/v1/workflows/{workflow_id}/executions",
        json={
            "version": "1.0.0",
            "input": {"message": "hello"},
            "idempotency_key": idempotency_key,
        },
        headers=headers,
    )
    assert execution_response.status_code == 202
    execution = execution_response.json()
    assert execution["status"] == "pending"
    duplicate = client.post(
        f"/api/v1/workflows/{workflow_id}/executions",
        json={
            "version": "1.0.0",
            "input": {"message": "hello"},
            "idempotency_key": idempotency_key,
        },
        headers=headers,
    )
    assert duplicate.status_code == 202
    assert duplicate.json()["id"] == execution["id"]
    completed = run_until_status(headers, execution["id"], {"succeeded"})

    result = client.get(f"/api/v1/executions/{execution['id']}", headers=headers)
    assert result.status_code == 200
    assert completed["status"] == "succeeded"
    assert result.json()["status"] == "succeeded"
    assert result.json()["output"]["result"] == {"key": "done", "value": True}
    assert len(client.get(f"/api/v1/executions/{execution['id']}/steps", headers=headers).json()) == 2
    assert len(client.get(f"/api/v1/executions/{execution['id']}/logs", headers=headers).json()) >= 5
    assert len(client.get(f"/api/v1/executions/{execution['id']}/traces", headers=headers).json()["spans"]) == 2
    assert len(client.get(f"/api/v1/executions/{execution['id']}/artifacts", headers=headers).json()) == 2


def test_agent_approval_memory_retry_and_cancel():
    headers = create_member()
    agent = client.post(
        "/api/v1/agents",
        json={
            "name": f"agent_{uuid.uuid4().hex[:6]}",
            "data": {
                "steps": [{"name": "respond", "tool": "echo", "input": {"payload": "$input"}}]
            },
        },
        headers=headers,
    )
    assert agent.status_code == 201
    agent_id = agent.json()["id"]

    runtime = client.put(
        f"/api/v1/agents/{agent_id}/runtime",
        json={
            "tools": ["echo"],
            "memory_enabled": True,
            "require_approval": True,
            "guardrails": {"max_input_bytes": 2048},
            "budgets": {"max_steps": 8, "max_runtime_seconds": 30, "max_tool_calls": 8},
        },
        headers=headers,
    )
    assert runtime.status_code == 200

    started = client.post(
        f"/api/v1/agents/{agent_id}/executions",
        json={"input": {"text": "approve me"}},
        headers=headers,
    )
    assert started.status_code == 202
    execution_id = started.json()["id"]
    waiting = run_until_status(headers, execution_id, {"waiting_approval"})

    approved = client.post(
        f"/api/v1/executions/{execution_id}/approval",
        json={"approved": True, "comment": "Reviewed"},
        headers=headers,
    )
    assert approved.status_code == 200
    finished = run_until_status(headers, execution_id, {"succeeded"})
    memories = client.get(f"/api/v1/agents/{agent_id}/memory", headers=headers)
    assert memories.status_code == 200
    assert len(memories.json()) == 1

    scheduled = client.post(
        f"/api/v1/agents/{agent_id}/executions",
        json={
            "input": {"text": "later"},
            "scheduled_at": "2099-01-01T00:00:00Z",
        },
        headers=headers,
    )
    assert scheduled.status_code == 202
    cancelled = client.post(
        f"/api/v1/executions/{scheduled.json()['id']}/cancel",
        headers=headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_workflow_retries_and_can_resume_after_failure():
    headers = create_member()
    workflow = client.post(
        "/api/v1/workflows",
        json={"name": f"retry_{uuid.uuid4().hex[:6]}"},
        headers=headers,
    )
    workflow_id = workflow.json()["id"]
    definition = client.post(
        f"/api/v1/workflows/{workflow_id}/versions",
        json={
            "version": "retry-v1",
            "max_attempts": 2,
            "retry_delay_seconds": 0,
            "steps": [{"name": "fails", "tool": "fail", "input": {"message": "expected"}}],
        },
        headers=headers,
    )
    assert definition.status_code == 201

    started = client.post(
        f"/api/v1/workflows/{workflow_id}/executions",
        json={"version": "retry-v1"},
        headers=headers,
    )
    execution_id = started.json()["id"]
    failed = run_until_status(headers, execution_id, {"failed"})
    assert failed["attempt"] == 2

    resumed = client.post(
        f"/api/v1/executions/{execution_id}/resume",
        headers=headers,
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "pending"


def test_application_worker_picks_up_durable_execution():
    with TestClient(app) as runtime_client:
        headers = create_member(runtime_client)
        workflow = runtime_client.post(
            "/api/v1/workflows",
            json={"name": f"worker_{uuid.uuid4().hex[:6]}"},
            headers=headers,
        )
        workflow_id = workflow.json()["id"]
        runtime_client.post(
            f"/api/v1/workflows/{workflow_id}/versions",
            json={
                "version": "worker-v1",
                "steps": [{"name": "echo", "tool": "echo", "input": {"value": "worker"}}],
            },
            headers=headers,
        )
        created = runtime_client.post(
            f"/api/v1/workflows/{workflow_id}/executions",
            json={"version": "worker-v1"},
            headers=headers,
        )
        assert created.status_code == 202
        execution_id = created.json()["id"]

        for _ in range(150):
            status_response = runtime_client.get(
                f"/api/v1/executions/{execution_id}",
                headers=headers,
            )
            if status_response.json()["status"] == "succeeded":
                break
            time.sleep(0.02)

        assert status_response.json()["status"] == "succeeded"
