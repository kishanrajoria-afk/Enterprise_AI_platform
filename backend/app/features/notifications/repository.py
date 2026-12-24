from app.db.resources import *
def list_notifications(owner_id): return list_domain_resources("notifications",owner_id)
def get_notification(resource_id): return get_domain_resource("notifications",resource_id)
def create_notification(data,owner_id): return create_domain_resource("notifications",data,owner_id)
def update_notification(resource_id,data): return update_domain_resource("notifications",resource_id,data)
def delete_notification(resource_id): return delete_domain_resource("notifications",resource_id)
