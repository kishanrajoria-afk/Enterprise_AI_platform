from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.knowledge_bases.service import *
from app.features.knowledge_bases.repository import update_knowledge_base,delete_knowledge_base
router=APIRouter(prefix="/knowledge-bases",tags=["knowledge bases"])
@router.get("",response_model=list[DomainResource])
def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes("knowledge_bases:read"))): return list_knowledge_base_records(user.id)
@router.post("",response_model=DomainResource,status_code=201)
def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes("knowledge_bases:write"))): return create_knowledge_base_record(data,user.id)
@router.get("/{resource_id}",response_model=DomainResource)
def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("knowledge_bases:read"))): return get_knowledge_base_record(resource_id)
@router.patch("/{resource_id}",response_model=DomainResource)
def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes("knowledge_bases:write"))):
 item=update_knowledge_base(resource_id,data)
 if not item: raise HTTPException(404,"Knowledge base not found")
 return item
@router.delete("/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("knowledge_bases:write"))):
 if not delete_knowledge_base(resource_id): raise HTTPException(404,"Knowledge base not found")
