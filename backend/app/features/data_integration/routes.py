from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.data_integration.service import *
from app.features.data_integration.repository import create_data_resource,update_data_resource,delete_data_resource
router=APIRouter(tags=["datasources and datasinks"])
def register(kind,path):
 @router.get(path,response_model=list[DomainResource])
 def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return list_data_records(kind,user.id)
 @router.post(path,response_model=DomainResource,status_code=201)
 def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))): return create_data_resource(kind,data,user.id)
 @router.get(path+"/{resource_id}",response_model=DomainResource)
 def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:read"))): return get_data_record(kind,resource_id)
 @router.patch(path+"/{resource_id}",response_model=DomainResource)
 def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  item=update_data_resource(kind,resource_id,data)
  if not item: raise HTTPException(404,f"{kind.title()} not found")
  return item
 @router.delete(path+"/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
 def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes(f"{kind}:write"))):
  if not delete_data_resource(kind,resource_id): raise HTTPException(404,f"{kind.title()} not found")
register("datasources","/datasources")
register("datasinks","/datasinks")
