from app.db.resources import *
DOMAIN="knowledge_bases"
def list_knowledge_bases(owner_id): return list_domain_resources(DOMAIN,owner_id)
def get_knowledge_base(resource_id): return get_domain_resource(DOMAIN,resource_id)
def create_knowledge_base(data,owner_id): return create_domain_resource(DOMAIN,data,owner_id)
def update_knowledge_base(resource_id,data): return update_domain_resource(DOMAIN,resource_id,data)
def delete_knowledge_base(resource_id): return delete_domain_resource(DOMAIN,resource_id)
