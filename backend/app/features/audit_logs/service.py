from fastapi import HTTPException
from app.features.audit_logs.repository import get_audit_log
def get_audit_log_record(resource_id):
 item=get_audit_log(resource_id)
 if not item: raise HTTPException(404,"Audit log not found")
 return item
