from fastapi import APIRouter
from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.database import engine
from app.core.observability import is_startup_complete

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "JKAIVerse API",
        "environment": settings.environment,
    }


@router.get("/health/live")
def liveness_check():
    return {"status": "alive"}


@router.get("/health/startup")
def startup_check():
    if not is_startup_complete():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Starting")
    return {"status": "started"}


@router.get("/health/ready")
def readiness_check():
    if not is_startup_complete():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Not ready")
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc
    return {"status": "ready"}
