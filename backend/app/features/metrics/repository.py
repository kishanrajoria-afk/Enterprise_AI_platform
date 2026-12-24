from app.db.resources import *
def list_metrics(owner_id): return list_domain_resources("metrics",owner_id)
def get_metric(resource_id): return get_domain_resource("metrics",resource_id)
def create_metric(data,owner_id): return create_domain_resource("metrics",data,owner_id)
def update_metric(resource_id,data): return update_domain_resource("metrics",resource_id,data)
def delete_metric(resource_id): return delete_domain_resource("metrics",resource_id)
