from fastapi import HTTPException
from app.features.datasets_feature_stores.repository import get_dataset_resource
def get_dataset_record(kind,resource_id):
 item=get_dataset_resource(kind,resource_id)
 if not item: raise HTTPException(404,f"{kind.title()} not found")
 return item
