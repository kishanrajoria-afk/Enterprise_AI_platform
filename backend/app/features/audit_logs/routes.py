from fastapi import APIRouter,Depends,HTTPException,Query
from app.core import audit as security_audit
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainResource
from app.features.audit_logs.repository import *
from app.features.audit_logs.service import get_audit_log_record
router=APIRouter(prefix="/audit-logs",tags=["audit logs"])
@router.get("/security")
def list_security_audit_events(
    limit:int=Query(default=100,ge=1,le=500),
    user=Depends(get_current_user),
    scope=Depends(require_api_scopes("audit_logs:read")),
):
    if user.tenant_role not in {"owner","admin"}:
        raise HTTPException(status_code=403,detail="Tenant administrator access is required")
    return security_audit.list_security_events(user.tenant_id,limit)

@router.get("",response_model=list[DomainResource])
def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes("audit_logs:read"))): return list_audit_logs(user.id)
@router.post("",response_model=DomainResource,status_code=201)
def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes("audit_logs:write"))): return create_audit_log(data,user.id)
@router.get("/{resource_id}",response_model=DomainResource)
def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("audit_logs:read"))): return get_audit_log_record(resource_id)
