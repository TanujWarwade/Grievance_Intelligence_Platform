from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings


def _build_engine():
    db_url = settings.DATABASE_URL
    connect_args = {}
    if db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_engine(
        db_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def ensure_indexes(target_engine=engine) -> None:
    """Ensure composite indexes exist even on pre-existing SQLite databases."""
    statements = [
        "CREATE INDEX IF NOT EXISTS ix_complaints_cluster_id ON complaints (cluster_id)",
        "CREATE INDEX IF NOT EXISTS ix_complaints_district_dept ON complaints (district, department)",
        "CREATE INDEX IF NOT EXISTS ix_complaints_status_priority ON complaints (status, priority)",
        "CREATE INDEX IF NOT EXISTS ix_complaints_dept_cat ON complaints (department, category)",
        "CREATE INDEX IF NOT EXISTS ix_complaints_district_status ON complaints (district, status)",
        "CREATE INDEX IF NOT EXISTS ix_interventions_cluster_id ON interventions (cluster_id)",
    ]
    with target_engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
