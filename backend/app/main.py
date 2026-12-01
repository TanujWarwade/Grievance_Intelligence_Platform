import json
import logging
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.cache import analytics_cache
from app.config import settings
from app.database import Base, SessionLocal, engine, ensure_indexes
from app.routers import ai, analytics, auth, complaints, governance, interventions
from app.seed import seed_database_if_empty

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)
logger = logging.getLogger("mp_grievance_api")

if settings.SENTRY_DSN.strip():
    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN.strip(),
        environment=settings.ENVIRONMENT,
        traces_sample_rate=0.2,
    )
    logger.info(json.dumps({"event": "sentry_initialized", "environment": settings.ENVIRONMENT}))


class ObservabilityMetrics:
    def __init__(self) -> None:
        self._lock = Lock()
        self.total_requests = 0
        self.error_responses = 0
        self._latencies_ms: deque[float] = deque(maxlen=500)

    def record(self, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self.total_requests += 1
            if status_code >= 500:
                self.error_responses += 1
            self._latencies_ms.append(latency_ms)

    def snapshot(self) -> dict:
        with self._lock:
            vals = sorted(self._latencies_ms)
            n = len(vals)
            p50 = round(vals[n // 2], 1) if n else 0.0
            p95 = round(vals[min(n - 1, int(n * 0.95))], 1) if n else 0.0
            return {
                "total_requests": self.total_requests,
                "server_error_count": self.error_responses,
                "sample_window": n,
                "p50_latency_ms": p50,
                "p95_latency_ms": p95,
            }


metrics_store = ObservabilityMetrics()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_indexes(engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()
    logger.info("Application startup complete (env=%s)", settings.ENVIRONMENT)
    if settings.ENVIRONMENT == "production" and "dev-secret" in settings.SECRET_KEY:
        logger.warning("Default development SECRET_KEY detected in production environment; set SECRET_KEY env var.")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-Powered Grievance Root-Cause Intelligence and Repeat-Complaint Prevention System "
        "for Madhya Pradesh Government Departments."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_and_observability_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    metrics_store.record(response.status_code, latency_ms)

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(latency_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

    logger.info(
        json.dumps(
            {
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "latency_ms": latency_ms,
            }
        )
    )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    content = {"detail": "An internal processing error occurred."}
    if settings.ENVIRONMENT != "production":
        content["error"] = str(exc)
    return JSONResponse(status_code=500, content=content)


app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(ai.router)
app.include_router(analytics.router)
app.include_router(interventions.router)
app.include_router(governance.router)


@app.get("/api/health")
def health_check():
    db_backend = "postgresql" if "postgres" in settings.effective_database_url else "sqlite"
    db_ok = True
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_backend": db_backend,
        "database_connected": db_ok,
        "redis_connected": analytics_cache._redis is not None,
        "sentry_enabled": bool(settings.SENTRY_DSN.strip()),
        "metrics": metrics_store.snapshot(),
    }
