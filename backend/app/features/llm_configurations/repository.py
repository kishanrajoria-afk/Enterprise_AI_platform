from app.db.resources import *
DOMAIN="llm_configurations"
def list_llm_configs(owner_id): return list_domain_resources(DOMAIN, owner_id)
def get_llm_config(resource_id): return get_domain_resource(DOMAIN, resource_id)
def create_llm_config(data, owner_id): return create_domain_resource(DOMAIN, data, owner_id)
def update_llm_config(resource_id, data): return update_domain_resource(DOMAIN, resource_id, data)
def delete_llm_config(resource_id): return delete_domain_resource(DOMAIN, resource_id)
