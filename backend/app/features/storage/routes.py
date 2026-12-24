import hashlib
import re
import uuid
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.dependencies import get_current_user, require_api_scopes
from app.core.object_storage import delete_object as delete_storage_object
from app.core.object_storage import get_bytes, put_bytes
from app.features.projects.repository import get_project_member_role
from app.features.storage import repository

router = APIRouter(prefix="/storage", tags=["object storage"])
_CATEGORIES = {"datasets", "artifacts", "logs", "generated"}
_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._ -]")
_SAFE_CONTENT_TYPE = re.compile(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+")


def _safe_file_name(value: str) -> str:
    name = value.replace("\\", "/").split("/")[-1].strip()
    name = _SAFE_FILENAME.sub("_", name)[:255]
    return name or "upload.bin"


def _require_storage_enabled() -> None:
    if not settings.object_storage_enabled or not settings.object_storage_bucket:
        raise HTTPException(status_code=503, detail="Object storage is not configured")


@router.get("")
def list_objects(
    category: str | None = Query(default=None, pattern="^(datasets|artifacts|logs|generated)$"),
    project_id: str | None = None,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("storage:read")),
):
    _require_storage_enabled()
    if project_id and not get_project_member_role(project_id, user.id):
        raise HTTPException(status_code=404, detail="Project not found")
    return repository.list_objects(user.id, category, project_id)


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_object(
    category: str = Form(...),
    file: UploadFile = File(...),
    project_id: str | None = Form(default=None),
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("storage:write")),
):
    _require_storage_enabled()
    if category not in _CATEGORIES:
        raise HTTPException(status_code=422, detail="Unsupported storage category")
    if project_id:
        role = get_project_member_role(project_id, user.id)
        if role is None:
            raise HTTPException(status_code=404, detail="Project not found")
        if role == "viewer":
            raise HTTPException(status_code=403, detail="Project viewer access cannot upload files")
    content = await file.read(settings.object_storage_max_upload_bytes + 1)
    if len(content) > settings.object_storage_max_upload_bytes:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the configured size limit")
    file_name = _safe_file_name(file.filename or "upload.bin")
    requested_content_type = file.content_type or ""
    content_type = (
        requested_content_type
        if len(requested_content_type) <= 255
        and _SAFE_CONTENT_TYPE.fullmatch(requested_content_type)
        else "application/octet-stream"
    )
    object_key = f"{category}/{user.id}/{uuid.uuid4().hex}/{file_name}"
    checksum = hashlib.sha256(content).hexdigest()
    put_bytes(object_key, content, content_type)
    try:
        return repository.create_object(
            owner_id=user.id,
            project_id=project_id,
            category=category,
            object_key=object_key,
            file_name=file_name,
            content_type=content_type,
            size_bytes=len(content),
            sha256=checksum,
        )
    except SQLAlchemyError:
        delete_storage_object(object_key)
        raise


@router.get("/{object_id}/download")
def download_object(
    object_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("storage:read")),
):
    _require_storage_enabled()
    record = repository.get_object(object_id, user.id)
    if record is None:
        raise HTTPException(status_code=404, detail="Stored object not found")
    content = get_bytes(record["object_key"])
    return StreamingResponse(
        BytesIO(content),
        media_type=record["content_type"],
        headers={
            "Content-Length": str(len(content)),
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(record['file_name'])}",
        },
    )


@router.delete("/{object_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_object(
    object_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("storage:write")),
):
    _require_storage_enabled()
    record = repository.get_object(object_id, user.id)
    if record is None:
        raise HTTPException(status_code=404, detail="Stored object not found")
    if record["owner_id"] != user.id and record["project_id"]:
        role = get_project_member_role(record["project_id"], user.id)
        if role not in {"owner", "admin", "member"}:
            raise HTTPException(status_code=403, detail="Project access does not permit deleting files")
    delete_storage_object(record["object_key"])
    if not repository.delete_object(object_id, user.id):
        raise HTTPException(status_code=409, detail="Stored object metadata changed during deletion")
