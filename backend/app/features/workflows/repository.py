from app.db.resources import *
DOMAIN="workflows"
def list_workflows(owner_id): return list_domain_resources(DOMAIN,owner_id)
def get_workflow(resource_id): return get_domain_resource(DOMAIN,resource_id)
def create_workflow(data,owner_id): return create_domain_resource(DOMAIN,data,owner_id)
def update_workflow(resource_id,data): return update_domain_resource(DOMAIN,resource_id,data)
def delete_workflow(resource_id): return delete_domain_resource(DOMAIN,resource_id)
