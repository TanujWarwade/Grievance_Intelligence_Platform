import asyncio

import httpx

from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import rate_limiter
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
    rate_limiter.reset()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await coro_fn(client)


async def _login(client: httpx.AsyncClient, username: str, password: str) -> str:
    resp = await client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_auth_error_handling_and_validation():
    async def scenario(client: httpx.AsyncClient):
        bad_login = await client.post(
            "/api/auth/login",
            json={"username": "state.nodal", "password": "WrongPassword"},
        )
        assert bad_login.status_code == 401

        unauth = await client.get("/api/analytics/dashboard")
        assert unauth.status_code == 401

        token = await _login(client, "state.nodal", "MpGov@2026")
        headers = {"Authorization": f"Bearer {token}"}

        bad_district = await client.post(
            "/api/complaints",
            headers=headers,
            json={
                "title": "Valid complaint title",
                "description": "Valid complaint description with enough text.",
                "district": "NonExistentDistrict",
            },
        )
        assert bad_district.status_code == 400

        not_found = await client.get("/api/complaints/999999", headers=headers)
        assert not_found.status_code == 404

        short_ai = await client.post(
            "/api/ai/analyze",
            headers=headers,
            json={"text": "hi"},
        )
        assert short_ai.status_code == 422

    asyncio.run(_run_with_client(scenario))


def test_pagination_filtering_sorting_and_resolution_quality():
    async def scenario(client: httpx.AsyncClient):
        token = await _login(client, "state.nodal", "MpGov@2026")
        headers = {"Authorization": f"Bearer {token}"}

        page1 = await client.get("/api/complaints?page=1&page_size=5&sort_by=district&sort_dir=asc", headers=headers)
        assert page1.status_code == 200
        body = page1.json()
        assert len(body["items"]) == 5
        assert body["total"] >= 200
        assert body["total_pages"] >= 40

        dash = await client.get("/api/analytics/dashboard", headers=headers)
        assert dash.status_code == 200
        dash_data = dash.json()
        assert "resolution_quality" in dash_data
        assert "repeat_location_hotspots" in dash_data
        assert "intervention_impact" in dash_data
        assert dash_data["resolution_quality"]["quality_score"] > 0
        assert len(dash_data["repeat_location_hotspots"]) >= 1

        summary = await client.get("/api/interventions/summary", headers=headers)
        assert summary.status_code == 200
        assert summary.json()["total_interventions"] >= 3

    asyncio.run(_run_with_client(scenario))


def test_end_to_end_grievance_intelligence_workflow():
    """
    E2E Workflow:
    Complaint submission -> AI analysis -> Classification -> Duplicate detection
    -> Root cause listing & verification -> Intervention creation & impact tracking -> Cleanup.
    """
    async def scenario(client: httpx.AsyncClient):
        token = await _login(client, "state.nodal", "MpGov@2026")
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Analyze text before submission
        text = "Severe drinking water pipeline leakage and muddy tap water in Ward 14 Kolar Bhopal"
        analyze = await client.post("/api/ai/analyze", headers=headers, json={"text": text, "district": "Bhopal"})
        assert analyze.status_code == 200
        a_data = analyze.json()
        assert a_data["predicted_department"] == "Public Health Engineering (Drinking Water)"

        # 2. Submit complaint (triggers classification + duplicate detection + PII scrubbing)
        created = await client.post(
            "/api/complaints",
            headers=headers,
            json={
                "title": "Pipeline leakage in Ward 14 Kolar",
                "description": f"{text}. Contact 9876543210.",
                "district": "Bhopal",
                "block_ward": "Ward 14 Kolar",
            },
        )
        assert created.status_code == 201
        comp = created.json()
        assert "[REDACTED-PHONE]" in comp["description"]
        assert comp["ai_predicted_department"] == "Public Health Engineering (Drinking Water)"

        # 3. Duplicate detection matches the newly created or existing similar complaints
        dup = await client.post(
            "/api/ai/duplicates",
            headers=headers,
            json={"text": text, "district": "Bhopal", "threshold": 0.35},
        )
        assert dup.status_code == 200
        assert len(dup.json()["matches"]) >= 1

        # 4. Root cause cluster verification
        clusters = (await client.get("/api/ai/root-causes", headers=headers)).json()
        assert len(clusters) >= 1
        cid = clusters[0]["id"]
        orig_status = clusters[0]["verification_status"]
        ver = await client.patch(
            f"/api/ai/root-causes/{cid}/verify",
            headers=headers,
            json={"verification_status": "Needs Field Inspection"},
        )
        assert ver.status_code == 200
        assert ver.json()["verification_status"] == "Needs Field Inspection"
        # Restore original verification status
        await client.patch(
            f"/api/ai/root-causes/{cid}/verify",
            headers=headers,
            json={"verification_status": orig_status},
        )

        # 5. Create & track intervention
        iv = await client.post(
            "/api/interventions",
            headers=headers,
            json={
                "cluster_id": cid,
                "title": "E2E Test Valve Inspection Ward 14",
                "problem_statement": "Repeated muddy water complaints in Ward 14 Kolar.",
                "possible_root_cause": "Corroded distribution valve near main junction.",
                "recommended_action": "Replace valve and flush main supply line.",
                "district": "Bhopal",
                "department": "Public Health Engineering (Drinking Water)",
                "priority": "High",
            },
        )
        assert iv.status_code == 201
        iv_id = iv.json()["id"]
        iv_upd = await client.patch(
            f"/api/interventions/{iv_id}",
            headers=headers,
            json={"status": "Completed", "post_intervention_complaints": 2, "impact_notes": "Verified drop"},
        )
        assert iv_upd.status_code == 200
        assert iv_upd.json()["status"] == "Completed"
        assert iv_upd.json()["post_intervention_complaints"] == 2

        # 6. Cleanup created test complaint
        deleted = await client.delete(f"/api/complaints/{comp['id']}", headers=headers)
        assert deleted.status_code == 200

    asyncio.run(_run_with_client(scenario))
