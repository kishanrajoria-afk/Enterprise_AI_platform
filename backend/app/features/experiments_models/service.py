from fastapi import HTTPException
from app.features.experiments_models.repository import get_model_domain_resource
def get_model_domain_record(kind,resource_id):
 item=get_model_domain_resource(kind,resource_id)
 if not item: raise HTTPException(404,f"{kind.title()} not found")
 return item
