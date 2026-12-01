import asyncio

import httpx

from app.database import Base, SessionLocal, engine
from app.main import app
from app.seed import seed_database_if_empty


def _ensure_seeded():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()


async def _run_with_client(coro_fn):
    _ensure_seeded()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await coro_fn(client)


async def _get_token(client: httpx.AsyncClient, username: str, password: str) -> str:
    resp = await client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_demo_accounts():
    async def scenario(client: httpx.AsyncClient):
        h = await client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        demo = await client.get("/api/auth/demo-accounts")
        assert demo.status_code == 200
        assert len(demo.json()["accounts"]) == 4

    asyncio.run(_run_with_client(scenario))


def test_rbac_and_complaints_crud_with_pii_redaction():
    async def scenario(client: httpx.AsyncClient):
        admin_token = await _get_token(client, "state.nodal", "MpGov@2026")
        auditor_token = await _get_token(client, "auditor.gov", "Audit@2026")

        forbidden = await client.post(
            "/api/complaints",
            headers={"Authorization": f"Bearer {auditor_token}"},
            json={
                "title": "Test water supply gap",
                "description": "No water supply in Ward 3 for 5 days.",
                "district": "Bhopal",
            },
        )
        assert forbidden.status_code == 403

        created = await client.post(
            "/api/complaints",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "title": "Drinking water supply stopped in Ward 12",
                "description": "Call me at 9876543210; tap water is muddy and stopped for 4 days.",
                "district": "Bhopal",
                "block_ward": "Ward 12 Kolar",
            },
        )
        assert created.status_code == 201, created.text
        data = created.json()
        assert "[REDACTED-PHONE]" in data["description"]
        assert "9876543210" not in data["description"]
        assert data["ai_predicted_department"] == "Public Health Engineering (Drinking Water)"

        cid = data["id"]
        patched = await client.patch(
            f"/api/complaints/{cid}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"status": "Resolved"},
        )
        assert patched.status_code == 200
        assert patched.json()["status"] == "Resolved"
        assert patched.json()["resolved_at"] is not None

        deleted = await client.delete(
            f"/api/complaints/{cid}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert deleted.status_code == 200
        assert deleted.json()["deleted"] is True

    asyncio.run(_run_with_client(scenario))


def test_bilingual_ai_analyzer_and_duplicates():
    async def scenario(client: httpx.AsyncClient):
        token = await _get_token(client, "analyst.phe", "Analyst@2026")
        headers = {"Authorization": f"Bearer {token}"}

        res_hi = await client.post(
            "/api/ai/analyze",
            headers=headers,
            json={
                "text": "पिछले पांच दिनों से नल में गंदा पानी आ रहा है और पाइपलाइन टूटी हुई है।",
                "district": "Bhopal",
            },
        )
        assert res_hi.status_code == 200, res_hi.text
        body = res_hi.json()
        assert body["detected_language"] == "hi"
        assert body["predicted_department"] == "Public Health Engineering (Drinking Water)"
        assert len(body["keywords"]) > 0
        assert len(body["similar_complaints"]) > 0

        res_en = await client.post(
            "/api/ai/duplicates",
            headers=headers,
            json={
                "text": "Distribution transformer burnt out twice this month, no electricity for 20 hours.",
                "district": "Indore",
                "threshold": 0.40,
            },
        )
        assert res_en.status_code == 200
        assert len(res_en.json()["matches"]) > 0

    asyncio.run(_run_with_client(scenario))


def test_dashboard_districts_predictive_root_causes_and_interventions():
    async def scenario(client: httpx.AsyncClient):
        token = await _get_token(client, "collector.bhopal", "Bhopal@2026")
        headers = {"Authorization": f"Bearer {token}"}

        dash = await client.get("/api/analytics/dashboard", headers=headers)
        assert dash.status_code == 200
        kpis = dash.json()["kpis"]
        assert kpis["total_complaints"] >= 200
        assert kpis["resolved_complaints"] + kpis["pending_complaints"] == kpis["total_complaints"]

        geo = await client.get("/api/analytics/districts", headers=headers)
        assert geo.status_code == 200
        assert geo.json()["district_count"] == 16

        pred = await client.get("/api/analytics/predictive", headers=headers)
        assert pred.status_code == 200
        assert len(pred.json()["monthly_series"]) >= 4
        assert any(p["forecast_count"] is not None for p in pred.json()["monthly_series"])

        rc = await client.get("/api/ai/root-causes", headers=headers)
        assert rc.status_code == 200
        clusters = rc.json()
        assert len(clusters) >= 3
        assert clusters[0]["is_ai_generated"] is True
        assert "not an established causal fact" in clusters[0]["disclaimer"]

        iv = await client.get("/api/interventions", headers=headers)
        assert iv.status_code == 200
        assert len(iv.json()) >= 3

        csv_resp = await client.get("/api/reports/export?format=csv", headers=headers)
        assert csv_resp.status_code == 200
        assert "Complaint Code" in csv_resp.text

        logs = await client.get("/api/governance/audit-logs", headers=headers)
        assert logs.status_code == 200
        assert len(logs.json()["items"]) >= 3

    asyncio.run(_run_with_client(scenario))
