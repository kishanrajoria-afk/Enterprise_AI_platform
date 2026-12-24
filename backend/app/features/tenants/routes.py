from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_authenticated_user, get_current_user
from app.features.tenants import repository
from app.features.tenants.schemas import TenantCreate, TenantMemberCreate, TenantResponse

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.get("", response_model=list[TenantResponse])
def list_tenants(user=Depends(get_authenticated_user)):
    return repository.list_user_tenants(user.id)


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
def create_tenant(data: TenantCreate, user=Depends(get_authenticated_user)):
    return repository.create_tenant(user.id, data.name, data.external_id)


@router.get("/{tenant_id}/members")
def list_tenant_members(tenant_id: str, user=Depends(get_current_user)):
    if user.tenant_id != tenant_id or user.tenant_role not in {"owner", "admin"}:
        raise HTTPException(status_code=403, detail="Tenant administrator access is required")
    return repository.list_members(tenant_id)


@router.post("/{tenant_id}/members", status_code=status.HTTP_204_NO_CONTENT)
def add_tenant_member(
    tenant_id: str,
    data: TenantMemberCreate,
    user=Depends(get_current_user),
):
    if user.tenant_id != tenant_id or user.tenant_role not in {"owner", "admin"}:
        raise HTTPException(status_code=403, detail="Tenant administrator access is required")
    if not repository.add_member(tenant_id, data.email, data.role):
        raise HTTPException(status_code=404, detail="Active user not found")


@router.delete("/{tenant_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_tenant_member(
    tenant_id: str,
    member_id: str,
    user=Depends(get_current_user),
):
    if user.tenant_id != tenant_id or user.tenant_role not in {"owner", "admin"}:
        raise HTTPException(status_code=403, detail="Tenant administrator access is required")
    if not repository.remove_member(tenant_id, member_id):
        raise HTTPException(status_code=404, detail="Tenant member not found")
