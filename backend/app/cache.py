"""Distributed Redis-backed + in-memory fallback TTL cache for analytics and AI similarity."""

import json
import logging
import time
from collections.abc import Callable
from datetime import datetime
from threading import RLock
from typing import Any, TypeVar

from app.config import settings

T = TypeVar("T")
logger = logging.getLogger("mp_grievance_api.cache")


def _json_default(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def create_redis_client(redis_url: str | None = None):
    """Create a Redis client if REDIS_URL/KV_URL is configured and reachable; otherwise return None."""
    url = (redis_url if redis_url is not None else settings.effective_redis_url).strip()
    if not url:
        return None
    try:
        import redis

        client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=1.5, socket_timeout=1.5)
        client.ping()
        logger.info("Connected to Redis cache/rate-limit backend")
        return client
    except Exception as exc:
        logger.warning("Redis unavailable (%s); falling back to in-memory cache/rate-limiter", exc)
        return None


class TTLCache:
    def __init__(self, default_ttl_seconds: float = 60.0, use_redis: bool = False) -> None:
        self._lock = RLock()
        self._store: dict[str, tuple[float, Any]] = {}
        self._default_ttl = default_ttl_seconds
        self._redis = create_redis_client() if use_redis else None

    def set_redis_client(self, client: Any | None) -> None:
        """Attach or detach a Redis client (useful for tests and runtime reconfiguration)."""
        with self._lock:
            self._redis = client

    def get_or_set(self, key: str, loader: Callable[[], T], ttl_seconds: float | None = None) -> T:
        ttl = self._default_ttl if ttl_seconds is None else ttl_seconds

        if self._redis is not None:
            try:
                cached_raw = self._redis.get(f"mp_grievance:{key}")
                if cached_raw is not None:
                    return json.loads(cached_raw)
            except Exception as exc:
                logger.warning("Redis read failed for %s (%s); using local fallback", key, exc)

        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is not None:
                expires_at, value = entry
                if now < expires_at:
                    return value

        value = loader()

        if self._redis is not None:
            try:
                serialized = json.dumps(value, default=_json_default)
                self._redis.setex(f"mp_grievance:{key}", max(1, int(ttl)), serialized)
            except Exception as exc:
                logger.warning("Redis write failed for %s (%s); stored locally", key, exc)

        with self._lock:
            self._store[key] = (time.monotonic() + ttl, value)
        return value

    def invalidate_prefix(self, prefix: str = "") -> None:
        if self._redis is not None:
            try:
                pattern = f"mp_grievance:{prefix}*" if prefix else "mp_grievance:*"
                keys = list(self._redis.scan_iter(match=pattern, count=200))
                if keys:
                    self._redis.delete(*keys)
            except Exception as exc:
                logger.warning("Redis invalidation failed (%s)", exc)

        with self._lock:
            if not prefix:
                self._store.clear()
                return
            keys = [k for k in self._store if k.startswith(prefix)]
            for k in keys:
                self._store.pop(k, None)


analytics_cache = TTLCache(default_ttl_seconds=60.0, use_redis=True)
similarity_cache = TTLCache(default_ttl_seconds=120.0, use_redis=False)


def invalidate_all_data_caches() -> None:
    """Clear analytics and similarity caches after any complaint/cluster mutation."""
    analytics_cache.invalidate_prefix()
    similarity_cache.invalidate_prefix()
