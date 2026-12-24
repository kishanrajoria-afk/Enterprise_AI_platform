from fastapi import HTTPException
from app.features.identity_functions.repository import get_identity_resource
def get_identity_record(kind,resource_id):
 item=get_identity_resource(kind,resource_id)
 if not item: raise HTTPException(404,"Identity or function item not found")
 return item
