import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from prometheus_client import (
    Counter,
    Histogram,
    REGISTRY,
    generate_latest,
)

from app.core.config import settings
from app.core.request_context import get_request_context

HTTP_REQUESTS = Counter(
    "jkaiverse_http_requests_total",
    "Completed HTTP requests",
    ("method", "route", "status"),
    registry=REGISTRY,
)
HTTP_REQUEST_DURATION = Histogram(
    "jkaiverse_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ("method", "route"),
    registry=REGISTRY,
)
WORKFLOW_EXECUTIONS = Counter(
    "jkaiverse_workflow_executions_total",
    "Workflow and agent execution attempts by resulting status",
    ("resource_kind", "status"),
    registry=REGISTRY,
)
WORKFLOW_DURATION = Histogram(
    "jkaiverse_workflow_execution_duration_seconds",
    "Workflow and agent execution duration in seconds",
    ("resource_kind",),
    registry=REGISTRY,
)
MODEL_CALLS = Counter(
    "jkaiverse_model_calls_total",
    "Model provider calls",
    ("adapter", "status"),
    registry=REGISTRY,
)
MODEL_DURATION = Histogram(
    "jkaiverse_model_call_duration_seconds",
    "Model provider call duration in seconds",
    ("adapter",),
    registry=REGISTRY,
)

_tracer_provider: TracerProvider | None = None
_startup_complete = False
_trace_context_propagator = TraceContextTextMapPropagator()


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        request_context = get_request_context()
        span_context = trace.get_current_span().get_span_context()
        entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": settings.otel_service_name,
        }
        request_id = request_context.request_id if request_context else None
        execution_id = request_context.execution_id if request_context else None
        if request_id:
            entry["request_id"] = request_id
        if execution_id:
            entry["execution_id"] = execution_id
        if span_context.is_valid:
            entry["trace_id"] = format(span_context.trace_id, "032x")
            entry["span_id"] = format(span_context.span_id, "016x")
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=True, separators=(",", ":"))


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def set_startup_complete(complete: bool) -> None:
    global _startup_complete
    _startup_complete = complete


def is_startup_complete() -> bool:
    return _startup_complete


def configure_tracing() -> TracerProvider:
    global _tracer_provider
    if _tracer_provider is not None:
        return _tracer_provider
    provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": settings.otel_service_name,
                "service.version": "0.1.0",
                "deployment.environment": settings.environment,
            }
        )
    )
    if settings.otel_exporter_otlp_endpoint:
        provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
            )
        )
    trace.set_tracer_provider(provider)
    _tracer_provider = provider
    return provider


def instrument_fastapi(app) -> None:
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=configure_tracing(),
        excluded_urls=r".*/metrics",
    )


def inject_trace_context() -> dict[str, str]:
    carrier: dict[str, str] = {}
    _trace_context_propagator.inject(carrier)
    return carrier


def extract_trace_context(carrier: dict[str, str] | None = None):
    return _trace_context_propagator.extract(carrier or {})


def metrics_payload() -> bytes:
    return generate_latest(REGISTRY)


def start_worker_metrics_server() -> None:
    if settings.metrics_enabled:
        from prometheus_client import start_http_server

        start_http_server(settings.metrics_port, addr="0.0.0.0")


def get_tracer(name: str):
    return trace.get_tracer(name)
