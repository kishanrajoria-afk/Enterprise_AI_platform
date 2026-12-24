import json
import logging

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)
_client: Redis | None = None


def _redis() -> Redis | None:
    global _client
    if not settings.redis_url:
        return None
    if _client is None:
        _client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def get_json(key: str):
    client = _redis()
    if client is None:
        return None
    try:
        value = client.get(key)
        return json.loads(value) if value else None
    except (RedisError, json.JSONDecodeError):
        logger.exception("Cache read failed for key %s", key)
        return None


def set_json(key: str, value, ttl_seconds: int | None = None) -> None:
    client = _redis()
    if client is None:
        return
    try:
        client.set(
            key,
            json.dumps(value, separators=(",", ":"), default=str),
            ex=ttl_seconds or settings.cache_ttl_seconds,
        )
    except RedisError:
        logger.exception("Cache write failed for key %s", key)


def delete(key: str) -> None:
    client = _redis()
    if client is None:
        return
    try:
        client.delete(key)
    except RedisError:
        logger.exception("Cache invalidation failed for key %s", key)
