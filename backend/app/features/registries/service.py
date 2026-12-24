from fastapi import HTTPException
from app.features.registries.repository import get_registry_resource
def get_registry_record(kind,resource_id):
 item=get_registry_resource(kind,resource_id)
 if not item: raise HTTPException(404,"Registry item not found")
 return item
