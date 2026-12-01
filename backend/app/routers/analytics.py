from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.ai.forecasting import build_predictive_analytics
from app.ai.nlp import MP_DISTRICTS
from app.cache import analytics_cache
from app.database import get_db
from app.models import Complaint, User
from app.routers.interventions import compute_intervention_summary
from app.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _compute_resolution_quality(complaints: list[Complaint]) -> dict:
    """Compute genuine resolution-quality metrics from timestamps, repeat recurrence, and escalations."""
    total = len(complaints)
    if total == 0:
        return {
            "avg_resolution_hours": 0.0,
            "repeat_recurrence_pct": 0.0,
            "escalation_pct": 0.0,
            "quality_score": 0.0,
            "department_quality": [],
        }

    resolved_hours: list[float] = []
    dept_buckets: dict[str, dict] = defaultdict(
        lambda: {"total": 0, "resolved": 0, "repeat": 0, "escalated": 0, "hours": []}
    )

    for c in complaints:
        bucket = dept_buckets[c.department]
        bucket["total"] += 1
        if c.status == "Resolved":
            bucket["resolved"] += 1
            if c.resolved_at and c.submitted_at and c.resolved_at >= c.submitted_at:
                hrs = (c.resolved_at - c.submitted_at).total_seconds() / 3600.0
                resolved_hours.append(hrs)
                bucket["hours"].append(hrs)
        if c.is_repeat:
            bucket["repeat"] += 1
        if c.status == "Escalated":
            bucket["escalated"] += 1

    avg_hours = round(sum(resolved_hours) / len(resolved_hours), 1) if resolved_hours else 0.0
    resolved_count = sum(1 for c in complaints if c.status == "Resolved")
    repeat_count = sum(1 for c in complaints if c.is_repeat)
    escalated_count = sum(1 for c in complaints if c.status == "Escalated")

    res_rate = (resolved_count / total) * 100.0
    repeat_pct = round((repeat_count / total) * 100.0, 1)
    esc_pct = round((escalated_count / total) * 100.0, 1)
    speed_bonus = max(0.0, 20.0 - min(20.0, avg_hours / 12.0)) if resolved_hours else 0.0
    quality_score = round(
        max(0.0, min(100.0, res_rate * 0.6 + speed_bonus + max(0.0, 20.0 - repeat_pct * 0.4 - esc_pct * 0.5))),
        1,
    )

    dept_quality = []
    for dept, b in dept_buckets.items():
        t = b["total"]
        d_res = (b["resolved"] / t) * 100.0
        d_rep = round((b["repeat"] / t) * 100.0, 1)
        d_esc = round((b["escalated"] / t) * 100.0, 1)
        d_hrs = round(sum(b["hours"]) / len(b["hours"]), 1) if b["hours"] else 0.0
        d_speed = max(0.0, 20.0 - min(20.0, d_hrs / 12.0)) if b["hours"] else 0.0
        d_score = round(
            max(0.0, min(100.0, d_res * 0.6 + d_speed + max(0.0, 20.0 - d_rep * 0.4 - d_esc * 0.5))),
            1,
        )
        dept_quality.append(
            {
                "department": dept,
                "short_name": dept.split("(")[-1].rstrip(")") if "(" in dept else dept,
                "avg_resolution_hours": d_hrs,
                "repeat_recurrence_pct": d_rep,
                "escalation_pct": d_esc,
                "quality_score": d_score,
            }
        )
    dept_quality.sort(key=lambda x: x["quality_score"], reverse=True)

    return {
        "avg_resolution_hours": avg_hours,
        "repeat_recurrence_pct": repeat_pct,
        "escalation_pct": esc_pct,
        "quality_score": quality_score,
        "department_quality": dept_quality,
    }


def _compute_repeat_location_hotspots(complaints: list[Complaint], limit: int = 8) -> list[dict]:
    """Identify recurring micro-locations (district + block/ward + service) with repeat concentration."""
    loc_map: dict[tuple[str, str, str, str], dict] = defaultdict(
        lambda: {"total": 0, "repeat": 0, "open": 0}
    )
    for c in complaints:
        key = (c.district, c.block_ward, c.department, c.category)
        loc_map[key]["total"] += 1
        if c.is_repeat:
            loc_map[key]["repeat"] += 1
        if c.status != "Resolved":
            loc_map[key]["open"] += 1

    hotspots = []
    for (dist, ward, dept, cat), vals in loc_map.items():
        if vals["total"] >= 2 or vals["repeat"] >= 1:
            hotspots.append(
                {
                    "district": dist,
                    "block_ward": ward,
                    "department": dept,
                    "category": cat,
                    "total_complaints": vals["total"],
                    "repeat_complaints": vals["repeat"],
                    "open_complaints": vals["open"],
                    "repeat_share_pct": round((vals["repeat"] / vals["total"]) * 100.0, 1),
                }
            )
    hotspots.sort(key=lambda x: (x["repeat_complaints"], x["total_complaints"]), reverse=True)
    return hotspots[:limit]


@router.get("/dashboard")
def get_dashboard_analytics(
    district: str | None = Query(default=None),
    department: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = f"analytics:dashboard:{district or 'all'}:{department or 'all'}"

    def _compute():
        query = db.query(
            Complaint.id,
            Complaint.complaint_code,
            Complaint.title,
            Complaint.district,
            Complaint.block_ward,
            Complaint.department,
            Complaint.category,
            Complaint.status,
            Complaint.priority,
            Complaint.is_repeat,
            Complaint.submitted_at,
            Complaint.resolved_at,
        )
        if district:
            query = query.filter(Complaint.district == district)
        if department:
            query = query.filter(Complaint.department == department)
        complaints = query.all()

        total = len(complaints)
        resolved = sum(1 for c in complaints if c.status == "Resolved")
        pending = sum(1 for c in complaints if c.status != "Resolved")
        strict_pending = sum(1 for c in complaints if c.status == "Pending")
        in_progress = sum(1 for c in complaints if c.status == "In Progress")
        escalated = sum(1 for c in complaints if c.status == "Escalated")
        repeat = sum(1 for c in complaints if c.is_repeat)
        resolution_pct = round((resolved / total) * 100, 1) if total else 0.0

        # District-wise stats
        dist_map = defaultdict(lambda: {"total": 0, "resolved": 0, "pending": 0, "repeat": 0})
        for c in complaints:
            d = dist_map[c.district]
            d["total"] += 1
            if c.status == "Resolved":
                d["resolved"] += 1
            else:
                d["pending"] += 1
            if c.is_repeat:
                d["repeat"] += 1

        district_stats = [
            {
                "district": name,
                "total": vals["total"],
                "resolved": vals["resolved"],
                "pending": vals["pending"],
                "repeat": vals["repeat"],
                "resolution_pct": round((vals["resolved"] / vals["total"]) * 100, 1) if vals["total"] else 0.0,
            }
            for name, vals in dist_map.items()
        ]
        district_stats.sort(key=lambda x: x["total"], reverse=True)

        # Department-wise stats
        dept_map = defaultdict(lambda: {"total": 0, "resolved": 0, "pending": 0, "repeat": 0})
        for c in complaints:
            d = dept_map[c.department]
            d["total"] += 1
            if c.status == "Resolved":
                d["resolved"] += 1
            else:
                d["pending"] += 1
            if c.is_repeat:
                d["repeat"] += 1

        department_stats = [
            {
                "department": name,
                "short_name": name.split("(")[-1].rstrip(")") if "(" in name else name,
                "total": vals["total"],
                "resolved": vals["resolved"],
                "pending": vals["pending"],
                "repeat": vals["repeat"],
                "resolution_pct": round((vals["resolved"] / vals["total"]) * 100, 1) if vals["total"] else 0.0,
            }
            for name, vals in dept_map.items()
        ]
        department_stats.sort(key=lambda x: x["total"], reverse=True)

        # Monthly complaint trends
        month_map = defaultdict(lambda: {"total": 0, "resolved": 0, "repeat": 0, "pending": 0})
        for c in complaints:
            m = c.submitted_at.strftime("%Y-%m")
            month_map[m]["total"] += 1
            if c.status == "Resolved":
                month_map[m]["resolved"] += 1
            else:
                month_map[m]["pending"] += 1
            if c.is_repeat:
                month_map[m]["repeat"] += 1

        monthly_trends = [
            {
                "month": m,
                "total": month_map[m]["total"],
                "resolved": month_map[m]["resolved"],
                "pending": month_map[m]["pending"],
                "repeat": month_map[m]["repeat"],
            }
            for m in sorted(month_map.keys())
        ]

        # High-priority issue alerts (Critical or Escalated unresolved complaints)
        high_priority = [
            c
            for c in complaints
            if c.status != "Resolved" and (c.priority == "Critical" or c.status == "Escalated")
        ]
        high_priority.sort(key=lambda c: c.submitted_at, reverse=True)
        high_priority_alerts = [
            {
                "id": c.id,
                "complaint_code": c.complaint_code,
                "title": c.title,
                "district": c.district,
                "department": c.department,
                "category": c.category,
                "priority": c.priority,
                "status": c.status,
                "is_repeat": c.is_repeat,
                "submitted_at": c.submitted_at,
            }
            for c in high_priority[:8]
        ]

        return {
            "kpis": {
                "total_complaints": total,
                "resolved_complaints": resolved,
                "pending_complaints": pending,
                "open_breakdown": {
                    "pending": strict_pending,
                    "in_progress": in_progress,
                    "escalated": escalated,
                },
                "repeat_complaints": repeat,
                "repeat_percentage": round((repeat / total) * 100, 1) if total else 0.0,
                "resolution_percentage": resolution_pct,
            },
            "district_stats": district_stats,
            "department_stats": department_stats,
            "monthly_trends": monthly_trends,
            "high_priority_alerts": high_priority_alerts,
            "resolution_quality": _compute_resolution_quality(complaints),
            "repeat_location_hotspots": _compute_repeat_location_hotspots(complaints),
            "intervention_impact": compute_intervention_summary(db),
        }

    return analytics_cache.get_or_set(cache_key, _compute)


@router.get("/districts")
def get_district_geographical_intelligence(
    department: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = f"analytics:districts:{department or 'all'}"

    def _compute():
        query = db.query(
            Complaint.id,
            Complaint.district,
            Complaint.block_ward,
            Complaint.department,
            Complaint.category,
            Complaint.status,
            Complaint.priority,
            Complaint.is_repeat,
        )
        if department:
            query = query.filter(Complaint.department == department)
        complaints = query.all()

        grouped = defaultdict(list)
        for c in complaints:
            grouped[c.district].append(c)

        max_count = max((len(v) for v in grouped.values()), default=1)
        districts_payload = []

        for dist_name, meta in MP_DISTRICTS.items():
            items = grouped.get(dist_name, [])
            total = len(items)
            resolved = sum(1 for c in items if c.status == "Resolved")
            pending = total - resolved
            repeat = sum(1 for c in items if c.is_repeat)
            critical = sum(1 for c in items if c.priority == "Critical" and c.status != "Resolved")
            dept_counts = Counter(c.department for c in items)
            cat_counts = Counter(c.category for c in items)

            dominant_dept = dept_counts.most_common(1)[0][0] if dept_counts else "None"
            top_categories = [{"category": k, "count": v} for k, v in cat_counts.most_common(3)]
            dept_breakdown = [
                {
                    "department": d,
                    "short_name": d.split("(")[-1].rstrip(")") if "(" in d else d,
                    "count": cnt,
                }
                for d, cnt in dept_counts.most_common()
            ]

            density_index = round((total / max_count) * 100, 1) if max_count else 0.0
            repeat_rate = round((repeat / total) * 100, 1) if total else 0.0
            hotspot_score = min(100, round(density_index * 0.5 + repeat_rate * 0.35 + critical * 4.5, 1))

            districts_payload.append(
                {
                    "district": dist_name,
                    "region": meta["region"],
                    "lat": meta["lat"],
                    "lng": meta["lng"],
                    "blocks": meta["blocks"],
                    "total_complaints": total,
                    "resolved_complaints": resolved,
                    "pending_complaints": pending,
                    "repeat_complaints": repeat,
                    "critical_open": critical,
                    "resolution_pct": round((resolved / total) * 100, 1) if total else 0.0,
                    "repeat_rate_pct": repeat_rate,
                    "density_index": density_index,
                    "hotspot_score": hotspot_score,
                    "is_hotspot": hotspot_score >= 58,
                    "dominant_department": dominant_dept,
                    "top_categories": top_categories,
                    "department_breakdown": dept_breakdown,
                }
            )

        districts_payload.sort(key=lambda d: d["hotspot_score"], reverse=True)
        return {
            "state": "Madhya Pradesh",
            "district_count": len(districts_payload),
            "hotspot_count": sum(1 for d in districts_payload if d["is_hotspot"]),
            "districts": districts_payload,
            "repeat_location_hotspots": _compute_repeat_location_hotspots(complaints, limit=10),
        }

    return analytics_cache.get_or_set(cache_key, _compute)


@router.get("/predictive")
def get_predictive_analytics(
    district: str | None = Query(default=None),
    department: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cache_key = f"analytics:predictive:{district or 'all'}:{department or 'all'}"

    def _compute():
        query = db.query(
            Complaint.id,
            Complaint.complaint_code,
            Complaint.title,
            Complaint.district,
            Complaint.block_ward,
            Complaint.department,
            Complaint.category,
            Complaint.status,
            Complaint.priority,
            Complaint.is_repeat,
            Complaint.submitted_at,
            Complaint.resolved_at,
        )
        if district:
            query = query.filter(Complaint.district == district)
        if department:
            query = query.filter(Complaint.department == department)
        complaints = query.all()
        return build_predictive_analytics(complaints)

    return analytics_cache.get_or_set(cache_key, _compute)
