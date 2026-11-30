from collections import Counter, defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.ai.forecasting import build_predictive_analytics
from app.ai.nlp import MP_DISTRICTS
from app.database import get_db
from app.models import Complaint, User
from app.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard")
def get_dashboard_analytics(
    district: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Complaint)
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
    }


@router.get("/districts")
def get_district_geographical_intelligence(
    department: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Complaint)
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
    }


@router.get("/predictive")
def get_predictive_analytics(
    district: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Complaint)
    if district:
        query = query.filter(Complaint.district == district)
    if department:
        query = query.filter(Complaint.department == department)
    complaints = query.all()
    return build_predictive_analytics(complaints)
