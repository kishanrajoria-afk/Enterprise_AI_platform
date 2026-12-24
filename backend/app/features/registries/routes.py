from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.registries.repository import *
from app.features.registries.service import get_registry_record
router=APIRouter(tags=["registries"])
def register(kind,path):
 @router.get(path,response_model=list[DomainResource])
 def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return list_registry_resources(kind,user.id)
 @router.post(path,response_model=DomainResource,status_code=201)
 def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))): return create_registry_resource(kind,data,user.id)
 @router.get(path+"/{resource_id}",response_model=DomainResource)
 def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return get_registry_record(kind,resource_id)
 @router.patch(path+"/{resource_id}",response_model=DomainResource)
 def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  item=update_registry_resource(kind,resource_id,data)
  if not item: raise HTTPException(404,"Registry item not found")
  return item
 @router.delete(path+"/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
 def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  if not delete_registry_resource(kind,resource_id): raise HTTPException(404,"Registry item not found")
register("openapi","/openapi-registry")
register("mcp","/mcp-registry")
