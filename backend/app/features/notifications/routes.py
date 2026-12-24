from fastapi import APIRouter,Depends,HTTPException,status
from app.core.dependencies import get_current_user,require_api_scopes
from app.features.domain_base import DomainCreate,DomainUpdate,DomainResource
from app.features.notifications.repository import *
from app.features.notifications.service import get_notification_record
router=APIRouter(prefix="/notifications",tags=["notifications"])
@router.get("",response_model=list[DomainResource])
def list_records(user=Depends(get_current_user),scope=Depends(require_api_scopes("notifications:read"))): return list_notifications(user.id)
@router.post("",response_model=DomainResource,status_code=201)
def create_record(data:DomainCreate,user=Depends(get_current_user),scope=Depends(require_api_scopes("notifications:write"))): return create_notification(data,user.id)
@router.get("/{resource_id}",response_model=DomainResource)
def get_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("notifications:read"))): return get_notification_record(resource_id)
@router.patch("/{resource_id}",response_model=DomainResource)
def patch_record(resource_id:str,data:DomainUpdate,user=Depends(get_current_user),scope=Depends(require_api_scopes("notifications:write"))):
 item=update_notification(resource_id,data)
 if not item: raise HTTPException(404,"Notification not found")
 return item
@router.delete("/{resource_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_record(resource_id:str,user=Depends(get_current_user),scope=Depends(require_api_scopes("notifications:write"))):
 if not delete_notification(resource_id): raise HTTPException(404,"Notification not found")
