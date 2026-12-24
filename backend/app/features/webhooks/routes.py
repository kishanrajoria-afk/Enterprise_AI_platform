from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.dependencies import get_current_user, require_api_scopes
from app.features.webhooks import service
from app.features.webhooks.schemas import WebhookCreate, WebhookResponse, WebhookSecretResponse

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.get("", response_model=list[WebhookResponse], response_model_exclude_none=True)
def list_webhooks(
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("webhooks:read")),
):
    return service.list_webhooks(user.id)


@router.post("", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
def create_webhook(
    data: WebhookCreate,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("webhooks:write")),
):
    return service.create_webhook(data, user.id)


@router.post("/{webhook_id}/rotate-secret", response_model=WebhookSecretResponse)
def rotate_secret(
    webhook_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("webhooks:write")),
):
    if user.tenant_role not in {"owner", "admin"}:
        raise HTTPException(status_code=403, detail="Tenant administrator access is required")
    return service.rotate_webhook_secret(webhook_id, user.id)


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(
    webhook_id: str,
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("webhooks:write")),
):
    service.delete_webhook(webhook_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
