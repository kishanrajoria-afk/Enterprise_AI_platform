from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class WorkflowStepDefinition(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    tool: str = Field(min_length=1, max_length=100)
    input: dict[str, Any] = Field(default_factory=dict)
    artifact: bool = True


class WorkflowDefinitionCreate(BaseModel):
    version: str = Field(pattern=r"^[0-9A-Za-z][0-9A-Za-z._-]{0,63}$")
    steps: list[WorkflowStepDefinition] = Field(min_length=1, max_length=100)
    max_attempts: int = Field(default=1, ge=1, le=10)
    retry_delay_seconds: int = Field(default=1, ge=0, le=3600)


class WorkflowDefinition(BaseModel):
    workflow_id: str
    version: str
    steps: list[WorkflowStepDefinition]
    max_attempts: int
    retry_delay_seconds: int
    created_by: str
    created_at: str


class ExecutionRequest(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    version: str | None = None
    scheduled_at: datetime | None = None
    max_attempts: int | None = Field(default=None, ge=1, le=10)
    retry_delay_seconds: int | None = Field(default=None, ge=0, le=3600)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class ExecutionResponse(BaseModel):
    id: str
    resource_kind: Literal["workflow", "agent"]
    resource_id: str
    definition_version: str | None
    status: str
    input: dict[str, Any]
    output: dict[str, Any] | None
    error: str | None
    attempt: int
    max_attempts: int
    scheduled_at: str | None
    trace_id: str
    created_at: str
    started_at: str | None
    completed_at: str | None


class AgentRuntimeConfig(BaseModel):
    tools: list[str] = Field(default_factory=lambda: ["echo", "set_value", "approval", "fail", "wait"])
    memory_enabled: bool = False
    require_approval: bool = False
    guardrails: dict[str, Any] = Field(default_factory=dict)
    budgets: dict[str, int] = Field(
        default_factory=lambda: {"max_steps": 20, "max_runtime_seconds": 300, "max_tool_calls": 50}
    )


class ApprovalDecision(BaseModel):
    approved: bool
    comment: str = Field(default="", max_length=2000)
