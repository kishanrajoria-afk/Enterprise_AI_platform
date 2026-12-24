from fastapi import APIRouter, Depends, HTTPException, status
from app.core.dependencies import get_current_user, require_api_scopes
from app.features.domain_base import DomainCreate, DomainUpdate, DomainResource
from app.features.agents.service import *
from app.features.agents.repository import update_agent, delete_agent

router = APIRouter(prefix="/agents", tags=["agents"])
@router.get("", response_model=list[DomainResource])
def list_records(user=Depends(get_current_user), scope=Depends(require_api_scopes("agents:read"))):
    return list_agent_records(user.id)
@router.post("", response_model=DomainResource, status_code=201)
def create_record(data: DomainCreate, user=Depends(get_current_user), scope=Depends(require_api_scopes("agents:write"))):
    return create_agent_record(data, user.id)
@router.get("/{resource_id}", response_model=DomainResource)
def get_record(resource_id: str, user=Depends(get_current_user), scope=Depends(require_api_scopes("agents:read"))):
    return get_agent_record(resource_id)
@router.patch("/{resource_id}", response_model=DomainResource)
def patch_record(resource_id: str, data: DomainUpdate, user=Depends(get_current_user), scope=Depends(require_api_scopes("agents:write"))):
    item = update_agent(resource_id, data)
    if not item: raise HTTPException(404, "Agent not found")
    return item
@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(resource_id: str, user=Depends(get_current_user), scope=Depends(require_api_scopes("agents:write"))):
    if not delete_agent(resource_id): raise HTTPException(404, "Agent not found")
