import json
import hashlib
import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from opentelemetry.trace import Status, StatusCode
from botocore.exceptions import BotoCoreError, ClientError

from app.core import broker
from app.core.config import settings
from app.core.observability import (
    WORKFLOW_DURATION,
    WORKFLOW_EXECUTIONS,
    extract_trace_context,
    get_tracer,
    inject_trace_context,
)
from app.core.object_storage import get_bytes, put_bytes
from app.core.request_context import get_request_context, request_context_scope
from app.features.executions import repository
from app.features.storage import repository as storage_repository
from app.features.executions.schemas import (
    AgentRuntimeConfig,
    WorkflowDefinitionCreate,
    WorkflowStepDefinition,
)

AVAILABLE_TOOLS = {"echo", "set_value", "approval", "fail", "wait"}
_tool_handlers = {}
logger = logging.getLogger(__name__)


def register_tool(name: str, handler) -> None:
    if not name or not callable(handler):
        raise ValueError("A tool name and callable handler are required")
    _tool_handlers[name] = handler


def _echo(tool_input: dict) -> dict:
    return tool_input.get("payload", tool_input.get("execution_input", {}))


def _set_value(tool_input: dict) -> dict:
    return {"key": tool_input.get("key"), "value": tool_input.get("value")}


def _fail(tool_input: dict) -> dict:
    raise RuntimeError(str(tool_input.get("message", "Tool execution failed")))


def _wait(tool_input: dict) -> dict:
    seconds = float(tool_input.get("seconds", 0))
    if seconds < 0 or seconds > 10:
        raise ValueError("wait tool seconds must be between 0 and 10")
    time.sleep(seconds)
    return {"waited_seconds": seconds}


register_tool("echo", _echo)
register_tool("set_value", _set_value)
register_tool("fail", _fail)
register_tool("wait", _wait)


def create_workflow_definition(
    workflow_id: str,
    definition: WorkflowDefinitionCreate,
    user_id: str,
) -> dict:
    if not repository.get_owned_resource("workflow", workflow_id, user_id):
        raise HTTPException(status_code=404, detail="Workflow not found")
    for step in definition.steps:
        if step.tool not in AVAILABLE_TOOLS:
            raise HTTPException(status_code=422, detail=f"Unsupported workflow tool: {step.tool}")
    try:
        return repository.save_workflow_version(
            workflow_id,
            definition.version,
            definition.model_dump(mode="json", exclude={"version"}),
            user_id,
        )
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc) or "unique constraint" in str(exc).lower():
            raise HTTPException(status_code=409, detail="Workflow version already exists") from exc
        raise


def get_workflow_definitions(workflow_id: str, user_id: str) -> list[dict]:
    if not repository.get_owned_resource("workflow", workflow_id, user_id):
        raise HTTPException(status_code=404, detail="Workflow not found")
    return repository.list_workflow_versions(workflow_id)


def get_agent_runtime(agent_id: str, user_id: str) -> dict:
    if not repository.get_owned_resource("agent", agent_id, user_id):
        raise HTTPException(status_code=404, detail="Agent not found")
    return repository.get_agent_runtime_config(agent_id) or {
        "agent_id": agent_id,
        **AgentRuntimeConfig().model_dump(),
    }


def update_agent_runtime(agent_id: str, config: AgentRuntimeConfig, user_id: str) -> dict:
    if not repository.get_owned_resource("agent", agent_id, user_id):
        raise HTTPException(status_code=404, detail="Agent not found")
    unknown_tools = set(config.tools) - AVAILABLE_TOOLS
    if unknown_tools:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported agent tools: {', '.join(sorted(unknown_tools))}",
        )
    if len(set(config.tools)) != len(config.tools):
        raise HTTPException(status_code=422, detail="Agent tools must be unique")
    guardrail_keys = {"max_input_bytes", "blocked_terms"}
    if set(config.guardrails) - guardrail_keys:
        raise HTTPException(status_code=422, detail="Unknown agent guardrail")
    max_input_bytes = config.guardrails.get("max_input_bytes", 1_000_000)
    if not isinstance(max_input_bytes, int) or not 1 <= max_input_bytes <= 10_000_000:
        raise HTTPException(status_code=422, detail="max_input_bytes must be between 1 and 10000000")
    blocked_terms = config.guardrails.get("blocked_terms", [])
    if (
        not isinstance(blocked_terms, list)
        or len(blocked_terms) > 100
        or any(not isinstance(term, str) or len(term) > 256 for term in blocked_terms)
    ):
        raise HTTPException(status_code=422, detail="blocked_terms must be a list of short strings")
    allowed_budgets = {"max_steps", "max_runtime_seconds", "max_tool_calls"}
    if set(config.budgets) - allowed_budgets:
        raise HTTPException(status_code=422, detail="Unknown execution budget")
    limits = {"max_steps": 100, "max_runtime_seconds": 3600, "max_tool_calls": 500}
    for key, value in config.budgets.items():
        if value < 1 or value > limits[key]:
            raise HTTPException(status_code=422, detail=f"Invalid {key} budget")
    return repository.save_agent_runtime_config(agent_id, config.model_dump(), user_id)


def _format_datetime(value) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def _agent_plan(resource: dict) -> list[dict]:
    content = json.loads(resource["data"] or "{}")
    configured_steps = content.get("steps") or []
    if configured_steps:
        return configured_steps
    return [{"name": "agent_run", "tool": "echo", "input": {"payload": "$input"}, "artifact": True}]


def start_workflow_execution(workflow_id: str, request, user_id: str) -> dict:
    if not repository.get_owned_resource("workflow", workflow_id, user_id):
        raise HTTPException(status_code=404, detail="Workflow not found")
    definition = repository.get_workflow_version(workflow_id, request.version)
    if definition is None:
        raise HTTPException(status_code=409, detail="Publish a workflow definition before execution")
    config = {
        "steps": definition["steps"],
        "max_runtime_seconds": 3600,
        "_observability": {
            "trace_context": inject_trace_context(),
            "request_id": (
                get_request_context().request_id if get_request_context() else None
            ),
        },
    }
    execution = repository.create_execution(
        resource_kind="workflow",
        resource_id=workflow_id,
        definition_version=definition["version"],
        owner_id=user_id,
        input_data=request.input,
        runtime_config=config,
        max_attempts=request.max_attempts or definition["max_attempts"],
        retry_delay_seconds=(
            definition["retry_delay_seconds"]
            if request.retry_delay_seconds is None
            else request.retry_delay_seconds
        ),
        scheduled_at=_format_datetime(request.scheduled_at),
        idempotency_key=request.idempotency_key,
    )
    broker.publish_execution(execution["id"])
    return execution


def start_agent_execution(agent_id: str, request, user_id: str) -> dict:
    resource = repository.get_owned_resource("agent", agent_id, user_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    runtime = repository.get_agent_runtime_config(agent_id) or AgentRuntimeConfig().model_dump()
    guardrails = runtime.get("guardrails", {})
    input_json = json.dumps(request.input, separators=(",", ":"), default=str)
    max_bytes = int(guardrails.get("max_input_bytes", 1_000_000))
    if max_bytes < 1 or len(input_json.encode("utf-8")) > max_bytes:
        raise HTTPException(status_code=422, detail="Agent input exceeds its configured size guardrail")
    blocked_terms = [str(term).lower() for term in guardrails.get("blocked_terms", [])]
    if any(term and term in input_json.lower() for term in blocked_terms):
        raise HTTPException(status_code=422, detail="Agent input violates a configured guardrail")

    content = json.loads(resource["data"] or "{}")
    try:
        steps = [
            item.model_dump()
            for item in (WorkflowStepDefinition.model_validate(step) for step in _agent_plan(resource))
        ]
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Agent steps contain an invalid tool definition") from exc
    if runtime.get("require_approval"):
        steps = [*steps, {"name": "human_approval", "tool": "approval", "input": {}, "artifact": False}]
    unknown = {step.get("tool") for step in steps} - AVAILABLE_TOOLS
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported agent tools: {', '.join(sorted(unknown))}")
    config = {
        **runtime,
        "steps": steps,
        "max_runtime_seconds": runtime.get("budgets", {}).get("max_runtime_seconds", 300),
        "max_tool_calls": runtime.get("budgets", {}).get("max_tool_calls", 50),
        "max_steps": runtime.get("budgets", {}).get("max_steps", 20),
        "agent_name": resource["name"],
        "memory_enabled": bool(runtime.get("memory_enabled")),
        "_observability": {
            "trace_context": inject_trace_context(),
            "request_id": (
                get_request_context().request_id if get_request_context() else None
            ),
        },
    }
    execution = repository.create_execution(
        resource_kind="agent",
        resource_id=agent_id,
        definition_version=None,
        owner_id=user_id,
        input_data=request.input,
        runtime_config=config,
        max_attempts=request.max_attempts or 1,
        retry_delay_seconds=(
            1 if request.retry_delay_seconds is None else request.retry_delay_seconds
        ),
        scheduled_at=_format_datetime(request.scheduled_at),
        idempotency_key=request.idempotency_key,
    )
    broker.publish_execution(execution["id"])
    return execution


def _check_agent_budgets(execution: dict, started: float, step_index: int):
    config = execution["config"]
    if execution["resource_kind"] != "agent":
        return
    if step_index >= config.get("max_steps", 20):
        raise RuntimeError("Agent exceeded its step budget")
    if step_index >= config.get("max_tool_calls", 50):
        raise RuntimeError("Agent exceeded its tool-call budget")
    if time.monotonic() - started > config.get("max_runtime_seconds", 300):
        raise RuntimeError("Agent exceeded its runtime budget")


def _run_execution(execution: dict, worker_id: str) -> None:
    config = execution["config"]
    steps = config["steps"]
    started = time.monotonic()
    output_by_name: dict[str, Any] = {}
    memory = (
        repository.get_recent_agent_memory(execution["resource_id"])
        if execution["resource_kind"] == "agent" and config.get("memory_enabled")
        else []
    )
    repository.add_event(
        execution["id"],
        "execution_started",
        f"Attempt {execution['attempt']} started",
        execution["trace_id"],
        data={"attempt": execution["attempt"]},
    )

    for index, step in enumerate(steps):
        repository.heartbeat_execution(execution["id"], worker_id)
        current = repository.get_execution_internal(execution["id"])
        if current is None:
            return
        if current["cancel_requested"]:
            repository.set_execution_status(execution["id"], "cancelled")
            repository.add_event(
                execution["id"], "execution_cancelled", "Execution cancelled",
                execution["trace_id"],
            )
            return
        completed = repository.get_completed_step(execution["id"], index)
        if completed:
            output_by_name[step["name"]] = (
                json.loads(completed["output_json"]) if completed["output_json"] else None
            )
            continue
        _check_agent_budgets(execution, started, index)
        tool = step["tool"]
        allowed = set(config.get("tools", AVAILABLE_TOOLS))
        if (
            execution["resource_kind"] == "agent"
            and tool not in allowed
            and not (tool == "approval" and config.get("require_approval"))
        ):
            raise RuntimeError(f"Agent tool is not allowed: {tool}")
        if tool == "approval":
            handler = None
        else:
            handler = _tool_handlers.get(tool)
        if tool != "approval" and handler is None:
            raise RuntimeError(f"No executor is registered for tool: {tool}")

        tool_input = dict(step.get("input") or {})
        if tool_input.get("payload") == "$input":
            tool_input["payload"] = execution["input"]
        tool_input.update(
            {
                "execution_input": execution["input"],
                "steps": dict(output_by_name),
            }
        )
        if memory:
            tool_input["memory"] = memory
        step_id, step_trace_id = repository.start_step(execution, index, step, tool_input)
        if tool == "approval":
            repository.finish_step(
                execution["id"],
                step_id,
                step_trace_id,
                owner_id=execution["owner_id"],
                status="waiting_approval",
                output={"required": True},
            )
            repository.set_execution_status(execution["id"], "waiting_approval")
            return
        try:
            with get_tracer(__name__).start_as_current_span("workflow.step") as span:
                span.set_attribute("workflow.execution_id", execution["id"])
                span.set_attribute("workflow.step.name", step["name"])
                span.set_attribute("workflow.tool", tool)
                result = handler(tool_input)
            output_by_name[step["name"]] = result
            repository.finish_step(
                execution["id"],
                step_id,
                step_trace_id,
                owner_id=execution["owner_id"],
                status="succeeded",
                output=result,
                artifact_name=step["name"] if step.get("artifact", True) else None,
            )
        except Exception as exc:
            message = str(exc)[:2000]
            repository.finish_step(
                execution["id"],
                step_id,
                step_trace_id,
                owner_id=execution["owner_id"],
                status="failed",
                error=message,
            )
            raise

    final_output = {"result": next(reversed(output_by_name.values()), None), "steps": output_by_name}
    repository.set_execution_status(execution["id"], "succeeded", output=final_output)
    repository.add_event(
        execution["id"], "execution_succeeded", "Execution completed",
        execution["trace_id"], data={"output": final_output},
    )
    if execution["resource_kind"] == "agent" and config.get("memory_enabled"):
        repository.store_agent_memory(
            execution["resource_id"],
            execution["id"],
            {"input": execution["input"], "output": final_output},
        )


def run_next_execution(worker_id: str | None = None) -> bool:
    worker = worker_id or f"worker_{uuid.uuid4().hex[:12]}"
    execution = repository.get_due_execution(worker)
    if execution is None:
        return False
    observability = execution["config"].get("_observability", {})
    with request_context_scope(
        actor_id=execution["owner_id"],
        tenant_id=execution["tenant_id"],
        request_id=observability.get("request_id"),
        method="WORKER",
        path=f"/executions/{execution['id']}",
        client_ip=None,
        execution_id=execution["id"],
    ):
        return _process_claimed_execution(execution, worker)


def _process_claimed_execution(execution: dict, worker: str) -> bool:
    observability = execution["config"].get("_observability", {})
    started = time.monotonic()
    with get_tracer(__name__).start_as_current_span(
        "workflow.execution",
        context=extract_trace_context(observability.get("trace_context")),
    ) as span:
        span.set_attribute("workflow.execution_id", execution["id"])
        span.set_attribute("workflow.resource_kind", execution["resource_kind"])
        span.set_attribute("workflow.attempt", execution["attempt"])
        span.set_attribute("workflow.internal_trace_id", execution["trace_id"])
        try:
            _run_execution(execution, worker)
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR, str(exc)[:200]))
            error = str(exc)[:2000] or type(exc).__name__
            repository.add_event(
                execution["id"], "execution_attempt_failed", error, execution["trace_id"],
                data={"attempt": execution["attempt"]},
            )
            if execution["attempt"] < execution["max_attempts"]:
                delay = min(execution["retry_delay_seconds"] * (2 ** max(0, execution["attempt"] - 1)), 3600)
                retry_at = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=delay)).isoformat(timespec="seconds")
                repository.schedule_retry(execution["id"], retry_at, error)
            else:
                repository.set_execution_status(execution["id"], "failed", error=error)
        _archive_execution_logs(execution)
        latest = repository.get_execution_internal(execution["id"])
        status_value = latest["status"] if latest else "unknown"
        span.set_attribute("workflow.status", status_value)
        WORKFLOW_EXECUTIONS.labels(execution["resource_kind"], status_value).inc()
        WORKFLOW_DURATION.labels(execution["resource_kind"]).observe(time.monotonic() - started)
        if latest and latest["tenant_id"]:
            event_type = {
                "succeeded": "execution.succeeded",
                "failed": "execution.failed",
                "cancelled": "execution.cancelled",
            }.get(latest["status"])
            if event_type:
                from app.features.webhooks.service import deliver_event

                try:
                    deliver_event(
                        latest["tenant_id"],
                        event_type,
                        {
                            "execution_id": latest["id"],
                            "resource_kind": latest["resource_kind"],
                            "resource_id": latest["resource_id"],
                            "status": latest["status"],
                            "trace_id": latest["trace_id"],
                        },
                    )
                except (HTTPException, ValueError):
                    logger.exception(
                        "Could not deliver webhook for workflow execution",
                        extra={"execution_id": execution["id"]},
                    )
    return True


def _archive_execution_logs(execution: dict) -> None:
    if not settings.object_storage_enabled:
        return
    events = repository.list_execution_events(execution["id"])
    content = b"".join(
        (json.dumps(event, separators=(",", ":"), default=str) + "\n").encode("utf-8")
        for event in events
    )
    object_key = f"logs/executions/{execution['owner_id']}/{execution['id']}.jsonl"
    try:
        put_bytes(object_key, content, "application/x-ndjson")
        storage_repository.upsert_execution_log(
            owner_id=execution["owner_id"],
            tenant_id=execution["tenant_id"],
            object_key=object_key,
            size_bytes=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
        )
    except (BotoCoreError, ClientError):
        logger.exception("Could not archive execution logs for %s", execution["id"])


def get_execution_record(execution_id: str, user_id: str):
    item = repository.get_execution(execution_id, user_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    return item


def get_execution_child_records(execution_id: str, user_id: str, kind: str):
    get_execution_record(execution_id, user_id)
    if kind == "steps":
        return repository.list_execution_steps(execution_id)
    if kind == "events":
        return repository.list_execution_events(execution_id)
    if kind == "artifacts":
        artifacts = repository.list_execution_artifacts(execution_id)
        if settings.object_storage_enabled:
            for artifact in artifacts:
                if artifact["object_key"]:
                    artifact["content"] = json.loads(get_bytes(artifact["object_key"]))
        return artifacts
    raise ValueError(f"Unsupported execution child collection: {kind}")


def cancel_execution(execution_id: str, user_id: str):
    get_execution_record(execution_id, user_id)
    if not repository.request_cancel(execution_id, user_id):
        raise HTTPException(status_code=409, detail="Execution is already complete")
    return get_execution_record(execution_id, user_id)


def resume_execution(execution_id: str, user_id: str):
    get_execution_record(execution_id, user_id)
    if not repository.resume_execution(execution_id, user_id):
        raise HTTPException(status_code=409, detail="Only failed or cancelled executions can be resumed")
    broker.publish_execution(execution_id)
    return get_execution_record(execution_id, user_id)


def decide_approval(execution_id: str, user_id: str, approved: bool, comment: str):
    get_execution_record(execution_id, user_id)
    if not repository.approve_execution(execution_id, user_id, approved, comment):
        raise HTTPException(status_code=409, detail="Execution is not waiting for approval")
    if approved:
        broker.publish_execution(execution_id)
    return get_execution_record(execution_id, user_id)
