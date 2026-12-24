from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.identity_functions.repository import *
from app.features.identity_functions.service import get_identity_record
router=APIRouter(tags=["identity and function registries"])
def register(kind,path):
 @router.get(path,response_model=list[DomainResource])
 def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return list_identity_resources(kind,user.id)
 @router.post(path,response_model=DomainResource,status_code=201)
 def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))): return create_identity_resource(kind,data,user.id)
 @router.get(path+"/{resource_id}",response_model=DomainResource)
 def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return get_identity_record(kind,resource_id)
 @router.patch(path+"/{resource_id}",response_model=DomainResource)
 def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  item=update_identity_resource(kind,resource_id,data)
  if not item: raise HTTPException(404,"Identity or function item not found")
  return item
 @router.delete(path+"/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
 def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  if not delete_identity_resource(kind,resource_id): raise HTTPException(404,"Identity or function item not found")
register("identity","/identity-registry")
register("functions","/function-registry")
