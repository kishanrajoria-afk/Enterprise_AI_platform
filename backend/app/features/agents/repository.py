from app.db.resources import *

def list_agents(owner_id): return list_domain_resources("agents", owner_id)
def get_agent(resource_id): return get_domain_resource("agents", resource_id)
def create_agent(data, owner_id): return create_domain_resource("agents", data, owner_id)
def update_agent(resource_id, data): return update_domain_resource("agents", resource_id, data)
def delete_agent(resource_id): return delete_domain_resource("agents", resource_id)
