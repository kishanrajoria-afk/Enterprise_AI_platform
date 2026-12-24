from fastapi import HTTPException
from app.features.data_integration.repository import *
def list_data_records(kind,owner_id): return list_data_resources(kind,owner_id)
def get_data_record(kind,resource_id):
 item=get_data_resource(kind,resource_id)
 if not item: raise HTTPException(404,f"{kind.title()} not found")
 return item
