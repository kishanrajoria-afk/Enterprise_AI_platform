from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.llm_configurations.service import *
from app.features.llm_configurations.repository import update_llm_config,delete_llm_config
router=APIRouter(prefix="/llm-configurations",tags=["LLM configurations"])
@router.get("",response_model=list[DomainResource])
def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes("llm:read"))): return list_llm_config_records(user.id)
@router.post("",response_model=DomainResource,status_code=201)
def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes("llm:write"))): return create_llm_config_record(data,user.id)
@router.get("/{resource_id}",response_model=DomainResource)
def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("llm:read"))): return get_llm_config_record(resource_id)
@router.patch("/{resource_id}",response_model=DomainResource)
def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes("llm:write"))):
 item=update_llm_config(resource_id,data)
 if not item: raise HTTPException(404,"LLM configuration not found")
 return item
@router.delete("/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("llm:write"))):
 if not delete_llm_config(resource_id): raise HTTPException(404,"LLM configuration not found")
