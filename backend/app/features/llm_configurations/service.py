from fastapi import HTTPException
from app.features.llm_configurations.repository import *
def list_llm_config_records(owner_id): return list_llm_configs(owner_id)
def get_llm_config_record(resource_id):
    item=get_llm_config(resource_id)
    if not item: raise HTTPException(404,"LLM configuration not found")
    return item
def create_llm_config_record(data, owner_id): return create_llm_config(data,owner_id)
