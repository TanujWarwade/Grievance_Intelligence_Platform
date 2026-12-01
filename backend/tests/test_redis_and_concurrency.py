import asyncio

import fakeredis
import httpx
import pytest
import redis as redis_lib
from fastapi import HTTPException

from app.cache import TTLCache
from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import SlidingWindowRateLimiter, rate_limiter
from app.seed import seed_database_if_empty


def _ensure_seeded():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()


def test_redis_distributed_ttl_cache_and_fallback():
    fake = fakeredis.FakeRedis(decode_responses=True)
    cache = TTLCache(default_ttl_seconds=30.0, use_redis=False)
    cache.set_redis_client(fake)

    calls = {"n": 0}

    def loader():
        calls["n"] += 1
        return {"count": calls["n"]}

    # First load populates Redis + memory
    assert cache.get_or_set("analytics:test", loader) == {"count": 1}
    assert fake.get("mp_grievance:analytics:test") is not None

    # Second worker cache sharing the same Redis server reads from Redis without calling loader
    worker2_cache = TTLCache(default_ttl_seconds=30.0, use_redis=False)
    worker2_cache.set_redis_client(fake)
    assert worker2_cache.get_or_set("analytics:test", loader) == {"count": 1}
    assert calls["n"] == 1

    # Prefix invalidation clears Redis key
    cache.invalidate_prefix("analytics:")
    assert fake.get("mp_grievance:analytics:test") is None

    # Graceful fallback if Redis raises ConnectionError
    class BrokenRedis:
        def get(self, _k):
            raise redis_lib.ConnectionError("Simulated Redis outage")

        def setex(self, _k, _t, _v):
            raise redis_lib.ConnectionError("Simulated Redis outage")

        def scan_iter(self, **_kw):
            raise redis_lib.ConnectionError("Simulated Redis outage")

    cache.set_redis_client(BrokenRedis())
    assert cache.get_or_set("analytics:fallback", loader) == {"count": 2}
    assert cache.get_or_set("analytics:fallback", loader) == {"count": 2}


def test_redis_multi_worker_distributed_rate_limiter_and_fallback():
    server = fakeredis.FakeServer()
    r1 = fakeredis.FakeRedis(server=server, decode_responses=True)
    r2 = fakeredis.FakeRedis(server=server, decode_responses=True)

    worker1 = SlidingWindowRateLimiter(use_redis=False)
    worker2 = SlidingWindowRateLimiter(use_redis=False)
    worker1.set_redis_client(r1)
    worker2.set_redis_client(r2)

    worker1.check("auth_login:203.0.113.10", max_requests=2, window_seconds=60)
    worker2.check("auth_login:203.0.113.10", max_requests=2, window_seconds=60)

    # 3rd request on worker1 must see shared count=2 and reject with HTTP 429
    with pytest.raises(HTTPException) as exc:
        worker1.check("auth_login:203.0.113.10", max_requests=2, window_seconds=60)
    assert exc.value.status_code == 429

    # Different IP is unaffected
    worker2.check("auth_login:203.0.113.11", max_requests=2, window_seconds=60)

    # Graceful fallback when Redis fails
    class BrokenPipeline:
        def zremrangebyscore(self, *_a):
            return self

        def zcard(self, *_a):
            return self

        def execute(self):
            raise redis_lib.ConnectionError("Simulated Redis down")

    class BrokenRedis:
        def pipeline(self):
            return BrokenPipeline()

    worker1.set_redis_client(BrokenRedis())
    worker1.check("fallback:ip", max_requests=2, window_seconds=60)


def test_concurrent_api_requests_and_security_headers():
    async def scenario():
        _ensure_seeded()
        rate_limiter.reset()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            health = await client.get("/api/health")
            assert health.status_code == 200
            assert health.headers.get("x-content-type-options") == "nosniff"
            assert health.headers.get("x-frame-options") == "DENY"
            assert health.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

            login = await client.post(
                "/api/auth/login",
                json={"username": "state.nodal", "password": "MpGov@2026"},
                headers={"X-Forwarded-For": "198.51.100.42"},
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            responses = await asyncio.gather(
                client.get("/api/analytics/dashboard", headers=headers),
                client.get("/api/analytics/districts", headers=headers),
                client.get("/api/analytics/predictive", headers=headers),
                client.get("/api/ai/root-causes", headers=headers),
                client.get("/api/interventions/summary", headers=headers),
                client.post(
                    "/api/ai/analyze",
                    headers=headers,
                    json={"text": "Drinking water supply stopped in Bhopal Ward 14"},
                ),
            )
            for resp in responses:
                assert resp.status_code == 200, resp.text

    asyncio.run(scenario())
