import asyncio
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import httpx
from alembic.config import Config

from alembic import command
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.seed import seed_database_if_empty


def test_alembic_upgrade_downgrade_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "alembic_test.db"
        cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")

        command.upgrade(cfg, "head")
        with closing(sqlite3.connect(db_path)) as conn:
            tables = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
        assert {"users", "complaints", "root_cause_clusters", "interventions", "audit_logs", "system_settings"}.issubset(tables)

        command.downgrade(cfg, "base")
        with closing(sqlite3.connect(db_path)) as conn:
            tables_after = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                if row[0] != "alembic_version"
            }
        assert tables_after == set()

        command.upgrade(cfg, "head")


def test_sqlite_backup_and_restore_integrity():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()

    src_path = settings.effective_database_url.replace("sqlite:///", "")
    if not Path(src_path).exists():
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        backup_path = Path(tmpdir) / "backup.db"
        with closing(sqlite3.connect(src_path)) as src_conn, closing(sqlite3.connect(backup_path)) as dst_conn:
            src_conn.backup(dst_conn)

        with closing(sqlite3.connect(src_path)) as src_conn, closing(sqlite3.connect(backup_path)) as dst_conn:
            src_count = src_conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
            dst_count = dst_conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
            assert src_count == dst_count and src_count >= 200


def test_observability_headers_and_production_demo_password_masking():
    async def scenario():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            res = await client.get("/api/health", headers={"X-Request-ID": "trace-abc-123"})
            assert res.status_code == 200
            assert res.headers.get("x-request-id") == "trace-abc-123"
            assert float(res.headers.get("x-process-time-ms", "-1")) >= 0.0
            body = res.json()
            assert body["database_connected"] is True
            assert body["metrics"]["total_requests"] >= 1

            orig_env = settings.ENVIRONMENT
            orig_expose = settings.EXPOSE_DEMO_PASSWORDS
            try:
                settings.ENVIRONMENT = "production"
                settings.EXPOSE_DEMO_PASSWORDS = False
                prod_demo = await client.get("/api/auth/demo-accounts")
                assert prod_demo.status_code == 200
                data = prod_demo.json()
                assert data["passwords_exposed"] is False
                assert all("demo_pass" not in acct for acct in data["accounts"])
            finally:
                settings.ENVIRONMENT = orig_env
                settings.EXPOSE_DEMO_PASSWORDS = orig_expose

    asyncio.run(scenario())
