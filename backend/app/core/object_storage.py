import logging
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _client():
    if not settings.object_storage_enabled or not settings.object_storage_bucket:
        raise RuntimeError("Object storage is not configured")
    client_options = {
        "service_name": "s3",
        "region_name": settings.object_storage_region,
    }
    if settings.object_storage_endpoint:
        client_options["endpoint_url"] = settings.object_storage_endpoint
        client_options["config"] = Config(s3={"addressing_style": "path"})
    if settings.object_storage_access_key:
        client_options["aws_access_key_id"] = settings.object_storage_access_key
    if settings.object_storage_secret_key:
        client_options["aws_secret_access_key"] = settings.object_storage_secret_key
    return boto3.client(**client_options)


def put_bytes(object_key: str, content: bytes, content_type: str) -> None:
    try:
        _client().put_object(
            Bucket=settings.object_storage_bucket,
            Key=object_key,
            Body=content,
            ContentType=content_type,
        )
    except (BotoCoreError, ClientError):
        logger.exception("Object storage write failed for key %s", object_key)
        raise


def get_bytes(object_key: str) -> bytes:
    try:
        response = _client().get_object(
            Bucket=settings.object_storage_bucket,
            Key=object_key,
        )
        return response["Body"].read()
    except (BotoCoreError, ClientError):
        logger.exception("Object storage read failed for key %s", object_key)
        raise


def delete_object(object_key: str) -> None:
    try:
        _client().delete_object(
            Bucket=settings.object_storage_bucket,
            Key=object_key,
        )
    except (BotoCoreError, ClientError):
        logger.exception("Object storage delete failed for key %s", object_key)
        raise
