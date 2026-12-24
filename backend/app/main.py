import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi import HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST
from starlette.middleware.sessions import SessionMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.observability import (
    HTTP_REQUESTS,
    HTTP_REQUEST_DURATION,
    configure_logging,
    configure_tracing,
    instrument_fastapi,
    set_startup_complete,
    metrics_payload,
)
from app.core.security_middleware import EnterpriseSecurityMiddleware
from app.db.database import init_database
from app.features.executions.service import run_next_execution

logger = logging.getLogger(__name__)
configure_logging()
configure_tracing()


async def _execution_worker():
    worker_id = f"worker_{uuid.uuid4().hex[:12]}"
    while True:
        try:
            processed = await asyncio.to_thread(run_next_execution, worker_id)
        except Exception:
            logger.exception("Execution worker failed while polling the queue")
            await asyncio.sleep(1)
            continue
        if not processed:
            await asyncio.sleep(0.5)


@asynccontextmanager
async def lifespan(_: FastAPI):
    set_startup_complete(False)
    init_database()
    set_startup_complete(True)
    worker = (
        asyncio.create_task(_execution_worker())
        if settings.worker_enabled
        else None
    )
    try:
        yield
    finally:
        set_startup_complete(False)
        if worker is not None:
            worker.cancel()
            try:
                await worker
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    same_site=settings.session_cookie_samesite.lower(),
    https_only=(
        settings.environment.lower() == "production"
        or settings.session_cookie_samesite.lower() == "none"
    ),
)
app.add_middleware(EnterpriseSecurityMiddleware)

app.include_router(api_router, prefix="/api/v1")

instrument_fastapi(app)


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    if not settings.metrics_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return Response(
        content=metrics_payload(),
        headers={"Content-Type": CONTENT_TYPE_LATEST},
    )


@app.middleware("http")
async def observe_http_requests(request, call_next):
    if not settings.metrics_enabled or request.url.path == "/metrics":
        return await call_next(request)
    started = asyncio.get_running_loop().time()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        route_name = getattr(route, "path", "unmatched")
        duration = asyncio.get_running_loop().time() - started
        HTTP_REQUESTS.labels(request.method, route_name, str(status_code)).inc()
        HTTP_REQUEST_DURATION.labels(request.method, route_name).observe(duration)


init_database()
set_startup_complete(True)
