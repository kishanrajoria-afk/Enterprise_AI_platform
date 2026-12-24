from contextvars import ContextVar
from contextlib import contextmanager
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class RequestContext:
    actor_id: str | None = None
    tenant_id: str | None = None
    request_id: str | None = None
    method: str | None = None
    path: str | None = None
    client_ip: str | None = None
    execution_id: str | None = None


_context: ContextVar[RequestContext | None] = ContextVar("request_context", default=None)


def set_request_context(**changes) -> None:
    current = _context.get() or RequestContext()
    _context.set(replace(current, **changes))


def get_request_context() -> RequestContext | None:
    return _context.get()


def get_current_tenant_id() -> str | None:
    current = _context.get()
    return current.tenant_id if current else None


def get_current_actor_id() -> str | None:
    current = _context.get()
    return current.actor_id if current else None


@contextmanager
def request_context_scope(**changes):
    current = _context.get() or RequestContext()
    token = _context.set(replace(current, **changes))
    try:
        yield
    finally:
        _context.reset(token)
