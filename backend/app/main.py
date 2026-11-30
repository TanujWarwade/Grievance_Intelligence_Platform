from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import ai, analytics, auth, complaints, governance, interventions
from app.seed import seed_database_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()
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


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal processing error occurred.", "error": str(exc)},
    )


app.include_router(auth.router)
app.include_router(complaints.router)
app.include_router(ai.router)
app.include_router(analytics.router)
app.include_router(interventions.router)
app.include_router(governance.router)


@app.get("/api/health")
def health_check():
    db_backend = "postgresql" if "postgres" in settings.DATABASE_URL else "sqlite"
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_backend": db_backend,
    }
