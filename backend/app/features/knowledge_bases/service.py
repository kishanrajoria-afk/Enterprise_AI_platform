from fastapi import HTTPException
from app.features.knowledge_bases.repository import *
def list_knowledge_base_records(owner_id): return list_knowledge_bases(owner_id)
def get_knowledge_base_record(resource_id):
 item=get_knowledge_base(resource_id)
 if not item: raise HTTPException(404,"Knowledge base not found")
 return item
def create_knowledge_base_record(data,owner_id): return create_knowledge_base(data,owner_id)
