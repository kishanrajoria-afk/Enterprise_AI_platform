import asyncio
import hashlib
import logging
import threading
import time
import uuid

from opentelemetry import trace
from redis import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.request_context import _context, RequestContext
from app.features.auth.security_repository import update_audit_status

logger = logging.getLogger(__name__)
_redis_client: Redis | None = None
_local_windows: dict[str, tuple[int, float]] = {}
_local_lock = threading.Lock()


class RequestTooLarge(Exception):
    pass


def _rate_limit_count(key: str, window_seconds: int) -> int:
    global _redis_client
    if settings.redis_url:
        if _redis_client is None:
            _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
        try:
            return int(
                _redis_client.eval(
                    "local n=redis.call('INCR',KEYS[1]); "
                    "if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]); end; return n",
                    1,
                    key,
                    window_seconds,
                )
            )
        except RedisError:
            logger.exception("Redis rate limiter unavailable")
            if settings.environment.lower() == "production":
                raise

    now = time.monotonic()
    with _local_lock:
        count, expires = _local_windows.get(key, (0, now + window_seconds))
        if expires <= now:
            count, expires = 0, now + window_seconds
        count += 1
        _local_windows[key] = (count, expires)
        return count


class EnterpriseSecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        request_id = uuid.uuid4().hex
        client = scope.get("client")
        client_ip = client[0] if client else "unknown"
        request_context_token = _context.set(
            RequestContext(
                request_id=request_id,
                method=scope.get("method"),
                path=scope.get("path"),
                client_ip=client_ip,
            )
        )
        response_started = False
        body_bytes = 0

        async def secured_send(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                if scope.get("method") in {"POST", "PUT", "PATCH", "DELETE"}:
                    await asyncio.to_thread(
                        update_audit_status, request_id, message.get("status", 500)
                    )
                response_headers = list(message.get("headers", []))
                span_context = trace.get_current_span().get_span_context()
                response_headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                        (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'; base-uri 'none'"),
                        (b"cross-origin-opener-policy", b"same-origin"),
                        (b"cross-origin-resource-policy", b"same-origin"),
                        (b"x-permitted-cross-domain-policies", b"none"),
                        (b"x-request-id", request_id.encode("ascii")),
                    ]
                )
                if span_context.is_valid:
                    response_headers.append(
                        (
                            b"x-trace-id",
                            format(span_context.trace_id, "032x").encode("ascii"),
                        )
                    )
                if scope.get("path", "").startswith("/api/v1/auth"):
                    response_headers.append((b"cache-control", b"no-store"))
                if settings.environment.lower() == "production":
                    response_headers.append(
                        (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
                    )
                message["headers"] = response_headers
            await send(message)

        async def limited_receive():
            nonlocal body_bytes
            message = await receive()
            if message["type"] == "http.request":
                body = message.get("body", b"")
                body_bytes += len(body)
                if body_bytes > settings.max_request_body_bytes:
                    raise RequestTooLarge
            return message

        try:
            content_length = headers.get(b"content-length")
            if content_length:
                try:
                    if int(content_length) > settings.max_request_body_bytes:
                        await self._send_error(413, "Request body exceeds the configured limit", secured_send)
                        return
                except ValueError:
                    await self._send_error(400, "Invalid Content-Length", secured_send)
                    return

            path = scope.get("path", "")
            if (
                scope.get("method") != "OPTIONS"
                and not path.startswith("/api/v1/health")
                and path != "/metrics"
            ):
                if path == "/api/v1/auth/register":
                    route_class = "auth-register"
                elif path in {"/api/v1/auth/login", "/api/v1/auth/login/mfa"}:
                    route_class = "auth-login"
                elif path.startswith("/api/v1/auth/"):
                    route_class = "auth-other"
                else:
                    route_class = "api"
                limit = settings.auth_rate_limit_requests if route_class.startswith("auth-") else settings.rate_limit_requests
                client_key = hashlib.sha256(
                    f"{client_ip}:{route_class}".encode("utf-8")
                ).hexdigest()
                try:
                    count = await asyncio.to_thread(
                        _rate_limit_count,
                        f"security:rate:{client_key}",
                        settings.rate_limit_window_seconds,
                    )
                except RedisError:
                    await self._send_error(503, "Request protection is temporarily unavailable", secured_send)
                    return
                if count > limit:
                    await self._send_error(429, "Rate limit exceeded", secured_send)
                    return

            await self.app(scope, limited_receive, secured_send)
        except RequestTooLarge:
            if response_started:
                raise
            await self._send_error(413, "Request body exceeds the configured limit", secured_send)
        finally:
            _context.reset(request_context_token)

    @staticmethod
    async def _send_error(status_code: int, detail: str, send) -> None:
        body = ('{"detail":"' + detail + '"}').encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
