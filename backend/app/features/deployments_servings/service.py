from fastapi import HTTPException
from app.features.deployments_servings.repository import get_deployment_resource
def get_deployment_record(kind,resource_id):
 item=get_deployment_resource(kind,resource_id)
 if not item: raise HTTPException(404,f"{kind.title()} not found")
 return item
