from fastapi import HTTPException
from app.features.notifications.repository import get_notification
def get_notification_record(resource_id):
 item=get_notification(resource_id)
 if not item: raise HTTPException(404,"Notification not found")
 return item
