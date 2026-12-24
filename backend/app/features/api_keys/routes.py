from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    get_current_user,
    require_api_scopes,
    require_roles,
)
from app.features.auth.schemas import UserRole
from app.features.api_keys.repository import (
    create_api_key,
    list_api_keys,
    revoke_api_key,
)
from app.features.api_keys.schemas import (
    ApiKeyCreate,
    ApiKeyCreated,
    ApiKeyResponse,
)

router = APIRouter(prefix="/api-keys", tags=["API keys"])


@router.post(
    "",
    response_model=ApiKeyCreated,
    status_code=status.HTTP_201_CREATED,
)
def create_key(
    data: ApiKeyCreate,
    user=Depends(require_roles(UserRole.admin, UserRole.member)),
    scope_user=Depends(require_api_scopes("api_keys:write")),
):
    return create_api_key(user.id, data)


@router.get("", response_model=list[ApiKeyResponse])
def list_keys(
    user=Depends(get_current_user),
    scope_user=Depends(require_api_scopes("api_keys:read")),
):
    return list_api_keys(user.id)


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_key(
    key_id: str,
    user=Depends(get_current_user),
    scope_user=Depends(require_api_scopes("api_keys:write")),
):
    if not revoke_api_key(user.id, key_id):
        raise HTTPException(status_code=404, detail="API key not found")
    return None
