from fastapi import HTTPException
from app.features.workflows.repository import *
def list_workflow_records(owner_id): return list_workflows(owner_id)
def get_workflow_record(resource_id):
 item=get_workflow(resource_id)
 if not item: raise HTTPException(404,"Workflow not found")
 return item
def create_workflow_record(data,owner_id): return create_workflow(data,owner_id)
