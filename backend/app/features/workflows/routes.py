from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.workflows.service import *
from app.features.workflows.repository import update_workflow,delete_workflow
router=APIRouter(prefix="/workflows",tags=["workflows"])
@router.get("",response_model=list[DomainResource])
def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes("workflows:read"))): return list_workflow_records(user.id)
@router.post("",response_model=DomainResource,status_code=201)
def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes("workflows:write"))): return create_workflow_record(data,user.id)
@router.get("/{resource_id}",response_model=DomainResource)
def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("workflows:read"))): return get_workflow_record(resource_id)
@router.patch("/{resource_id}",response_model=DomainResource)
def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes("workflows:write"))):
 item=update_workflow(resource_id,data)
 if not item: raise HTTPException(404,"Workflow not found")
 return item
@router.delete("/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("workflows:write"))):
 if not delete_workflow(resource_id): raise HTTPException(404,"Workflow not found")
