from app.db.resources import *
def list_audit_logs(owner_id): return list_domain_resources("audit_logs",owner_id)
def get_audit_log(resource_id): return get_domain_resource("audit_logs",resource_id)
def create_audit_log(data,owner_id): return create_domain_resource("audit_logs",data,owner_id)
