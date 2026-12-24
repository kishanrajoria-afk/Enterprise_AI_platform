from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.dependencies import get_current_user, require_api_scopes
from app.features.executions import repository
from app.features.executions.schemas import (
    AgentRuntimeConfig,
    ApprovalDecision,
    ExecutionRequest,
    ExecutionResponse,
    WorkflowDefinition,
    WorkflowDefinitionCreate,
)
from app.features.executions.service import (
    cancel_execution,
    create_workflow_definition,
    decide_approval,
    get_agent_runtime,
    get_execution_child_records,
    get_execution_record,
    get_workflow_definitions,
    resume_execution,
    start_agent_execution,
    start_workflow_execution,
    update_agent_runtime,
)

router = APIRouter(tags=["executions"])


@router.post(
    "/workflows/{workflow_id}/versions",
    response_model=WorkflowDefinition,
    status_code=status.HTTP_201_CREATED,
)
def publish_workflow_version(
    workflow_id: str,
    data: WorkflowDefinitionCreate,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("workflows:write")),
):
    return create_workflow_definition(workflow_id, data, user.id)


@router.get(
    "/workflows/{workflow_id}/versions",
    response_model=list[WorkflowDefinition],
)
def list_workflow_versions(
    workflow_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("workflows:read")),
):
    return get_workflow_definitions(workflow_id, user.id)


@router.post(
    "/workflows/{workflow_id}/executions",
    response_model=ExecutionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_workflow(
    workflow_id: str,
    data: ExecutionRequest,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("workflows:execute")),
):
    return start_workflow_execution(workflow_id, data, user.id)


@router.get(
    "/workflows/{workflow_id}/executions",
    response_model=list[ExecutionResponse],
)
def list_workflow_executions(
    workflow_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("workflows:read")),
):
    if not repository.get_owned_resource("workflow", workflow_id, user.id):
        raise HTTPException(status_code=404, detail="Workflow not found")
    return repository.list_executions(user.id, "workflow", workflow_id)


@router.get("/agents/{agent_id}/runtime", response_model=AgentRuntimeConfig)
def get_agent_runtime_config(
    agent_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("agents:read")),
):
    return get_agent_runtime(agent_id, user.id)


@router.put("/agents/{agent_id}/runtime", response_model=AgentRuntimeConfig)
def put_agent_runtime_config(
    agent_id: str,
    data: AgentRuntimeConfig,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("agents:write")),
):
    return update_agent_runtime(agent_id, data, user.id)


@router.get("/agents/{agent_id}/memory")
def list_agent_memory(
    agent_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("agents:read")),
):
    if not repository.get_owned_resource("agent", agent_id, user.id):
        raise HTTPException(status_code=404, detail="Agent not found")
    return repository.get_recent_agent_memory(agent_id, limit=100)


@router.post(
    "/agents/{agent_id}/executions",
    response_model=ExecutionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_agent(
    agent_id: str,
    data: ExecutionRequest,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("agents:execute")),
):
    return start_agent_execution(agent_id, data, user.id)


@router.get(
    "/agents/{agent_id}/executions",
    response_model=list[ExecutionResponse],
)
def list_agent_executions(
    agent_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("agents:read")),
):
    if not repository.get_owned_resource("agent", agent_id, user.id):
        raise HTTPException(status_code=404, detail="Agent not found")
    return repository.list_executions(user.id, "agent", agent_id)


@router.get("/executions", response_model=list[ExecutionResponse])
def list_all_executions(
    resource_kind: str | None = Query(default=None, pattern="^(workflow|agent)$"),
    resource_id: str | None = None,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    return repository.list_executions(user.id, resource_kind, resource_id)


@router.get("/executions/{execution_id}", response_model=ExecutionResponse)
def get_execution(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    return get_execution_record(execution_id, user.id)


@router.get("/executions/{execution_id}/steps")
def get_execution_steps(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    return get_execution_child_records(execution_id, user.id, "steps")


@router.get("/executions/{execution_id}/logs")
def get_execution_logs(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    return get_execution_child_records(execution_id, user.id, "events")


@router.get("/executions/{execution_id}/traces")
def get_execution_traces(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    execution = get_execution_record(execution_id, user.id)
    return {
        "trace_id": execution["trace_id"],
        "spans": get_execution_child_records(execution_id, user.id, "steps"),
        "events": get_execution_child_records(execution_id, user.id, "events"),
    }


@router.get("/executions/{execution_id}/artifacts")
def get_execution_artifacts(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:read")),
):
    return get_execution_child_records(execution_id, user.id, "artifacts")


@router.post("/executions/{execution_id}/cancel", response_model=ExecutionResponse)
def cancel_execution_route(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:write")),
):
    return cancel_execution(execution_id, user.id)


@router.post("/executions/{execution_id}/resume", response_model=ExecutionResponse)
def resume_execution_route(
    execution_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:write")),
):
    return resume_execution(execution_id, user.id)


@router.post("/executions/{execution_id}/approval", response_model=ExecutionResponse)
def decide_execution_approval(
    execution_id: str,
    data: ApprovalDecision,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("executions:approve")),
):
    return decide_approval(execution_id, user.id, data.approved, data.comment)
