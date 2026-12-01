import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.cache import analytics_cache
from app.config import settings
from app.database import Base, SessionLocal, engine, ensure_indexes
from app.routers import ai, analytics, auth, complaints, governance, interventions
from app.seed import seed_database_if_empty

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("mp_grievance_api")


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
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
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
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_backend": db_backend,
        "redis_connected": analytics_cache._redis is not None,
    }
