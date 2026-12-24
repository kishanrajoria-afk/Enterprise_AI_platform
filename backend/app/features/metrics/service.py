from fastapi import HTTPException
from app.features.metrics.repository import get_metric
def get_metric_record(resource_id):
 item=get_metric(resource_id)
 if not item: raise HTTPException(404,"Metric not found")
 return item
