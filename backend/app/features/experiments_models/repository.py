from app.db.resources import *
def list_model_domain_resources(kind,owner_id): return list_domain_resources(kind,owner_id)
def get_model_domain_resource(kind,resource_id): return get_domain_resource(kind,resource_id)
def create_model_domain_resource(kind,data,owner_id): return create_domain_resource(kind,data,owner_id)
def update_model_domain_resource(kind,resource_id,data): return update_domain_resource(kind,resource_id,data)
def delete_model_domain_resource(kind,resource_id): return delete_domain_resource(kind,resource_id)
