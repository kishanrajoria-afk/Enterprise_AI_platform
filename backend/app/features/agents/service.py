from fastapi import HTTPException
from app.features.agents.repository import *

def list_agent_records(owner_id): return list_agents(owner_id)
def get_agent_record(resource_id):
    item = get_agent(resource_id)
    if not item: raise HTTPException(404, "Agent not found")
    return item
def create_agent_record(data, owner_id):
    try: return create_agent(data, owner_id)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc): raise HTTPException(409, "Agent name already exists")
        raise
