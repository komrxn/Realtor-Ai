"""
Lightweight Redis client wrapper with graceful fallback
"""
from typing import Optional
import json
import redis
from config.settings import config


class RedisClient:
    def __init__(self, url: str, enabled: bool):
        self.enabled = enabled
        self._client: Optional[redis.Redis] = None
        if self.enabled:
            self._client = redis.from_url(url, decode_responses=True)

    def get_json(self, key: str):
        if not self.enabled or not self._client:
            return None
        data = self._client.get(key)
        return json.loads(data) if data else None

    def set_json(self, key: str, value, ex_seconds: Optional[int] = None):
        if not self.enabled or not self._client:
            return
        self._client.set(key, json.dumps(value), ex=ex_seconds)

    def delete(self, key: str):
        if not self.enabled or not self._client:
            return
        self._client.delete(key)


redis_client = RedisClient(config.REDIS_URL, config.REDIS_ENABLED)


