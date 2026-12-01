import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.ai.recommender import ROLE_BY_DEPARTMENT, build_interventions_from_clusters
from app.cache import analytics_cache
from app.database import get_db
from app.models import Intervention, RootCauseCluster, User
from app.schemas import InterventionCreate, InterventionOut, InterventionUpdate
from app.security import get_current_user, record_audit_log, require_roles

router = APIRouter(prefix="/api/interventions", tags=["Recommendations & Interventions"])


def _to_out(item: Intervention) -> InterventionOut:
    try:
        series = json.loads(item.trend_series_json) if item.trend_series_json else []
    except json.JSONDecodeError:
        series = []
    return InterventionOut(
        id=item.id,
        intervention_code=item.intervention_code,
        cluster_id=item.cluster_id,
        title=item.title,
        problem_statement=item.problem_statement,
        possible_root_cause=item.possible_root_cause,
        recommended_action=item.recommended_action,
        district=item.district,
        department=item.department,
        assigned_officer_role=item.assigned_officer_role,
        status=item.status,
        priority=item.priority,
        ai_confidence=item.ai_confidence,
        is_ai_generated=item.is_ai_generated,
        baseline_monthly_complaints=item.baseline_monthly_complaints,
        post_intervention_complaints=item.post_intervention_complaints,
        impact_notes=item.impact_notes,
        trend_series=series,
        approved_by=item.approved_by,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def compute_intervention_summary(db: Session) -> dict:
    """Compute aggregate repeat-complaint reduction analytics across tracked interventions."""
    items = db.query(Intervention).all()
    tracked = [i for i in items if i.post_intervention_complaints is not None and i.baseline_monthly_complaints > 0]
    total_baseline = sum(i.baseline_monthly_complaints for i in tracked)
    total_post = sum(i.post_intervention_complaints for i in tracked if i.post_intervention_complaints is not None)
    reduction_pct = (
        round(((total_baseline - total_post) / total_baseline) * 100, 1) if total_baseline > 0 else 0.0
    )
    status_counts = {
        "Recommended": sum(1 for i in items if i.status == "Recommended"),
        "Approved": sum(1 for i in items if i.status == "Approved"),
        "In Progress": sum(1 for i in items if i.status == "In Progress"),
        "Completed": sum(1 for i in items if i.status == "Completed"),
        "Deferred": sum(1 for i in items if i.status == "Deferred"),
    }
    return {
        "total_interventions": len(items),
        "tracked_with_post_metrics": len(tracked),
        "total_baseline_complaints": total_baseline,
        "total_post_intervention_complaints": total_post,
        "net_complaint_reduction": max(0, total_baseline - total_post),
        "avg_reduction_pct": reduction_pct,
        "status_counts": status_counts,
    }


@router.get("/summary")
def get_interventions_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return compute_intervention_summary(db)


@router.get("", response_model=list[InterventionOut])
def list_interventions(
    status_filter: str | None = Query(default=None, alias="status"),
    district: str | None = Query(default=None),
    department: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Intervention)
    if status_filter:
        query = query.filter(Intervention.status == status_filter)
    if district:
        query = query.filter(Intervention.district == district)
    if department:
        query = query.filter(Intervention.department == department)

    rows = query.order_by(Intervention.id.asc()).all()
    return [_to_out(r) for r in rows]


@router.post("", response_model=InterventionOut, status_code=status.HTTP_201_CREATED)
def create_intervention(
    payload: InterventionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    max_id = db.query(Intervention.id).order_by(Intervention.id.desc()).first()
    next_num = (max_id[0] + 1) if max_id else 1
    code = f"INT-2026-{next_num:03d}"

    series = [
        {"period": "Week -2 (Before)", "complaints": 8},
        {"period": "Week -1 (Baseline)", "complaints": 10},
    ]
    item = Intervention(
        intervention_code=code,
        cluster_id=payload.cluster_id,
        title=payload.title.strip(),
        problem_statement=payload.problem_statement.strip(),
        possible_root_cause=payload.possible_root_cause.strip(),
        recommended_action=payload.recommended_action.strip(),
        district=payload.district.strip(),
        department=payload.department.strip(),
        assigned_officer_role=payload.assigned_officer_role.strip()
        or ROLE_BY_DEPARTMENT.get(payload.department, "District Nodal Officer"),
        status="Recommended",
        priority=payload.priority,
        ai_confidence=0.80,
        is_ai_generated=False,
        baseline_monthly_complaints=10,
        post_intervention_complaints=None,
        impact_notes="Created by officer for preventive action tracking.",
        trend_series_json=json.dumps(series),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    analytics_cache.invalidate_prefix("analytics:")

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="INTERVENTION_CREATED",
        resource_type="Intervention",
        resource_id=item.intervention_code,
        details=f"Logged preventive intervention for {item.district} ({item.department}).",
    )
    return _to_out(item)


@router.patch("/{intervention_id}", response_model=InterventionOut)
def update_intervention(
    intervention_id: int,
    payload: InterventionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer"])),
):
    item = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found")

    changes = []
    if payload.status and payload.status != item.status:
        changes.append(f"status: {item.status} -> {payload.status}")
        item.status = payload.status
        if payload.status in ("Approved", "In Progress", "Completed") and not item.approved_by:
            item.approved_by = current_user.username

    if payload.assigned_officer_role:
        item.assigned_officer_role = payload.assigned_officer_role.strip()

    if payload.impact_notes is not None:
        item.impact_notes = payload.impact_notes.strip()
        changes.append("updated impact notes")

    if payload.post_intervention_complaints is not None:
        item.post_intervention_complaints = payload.post_intervention_complaints
        changes.append(f"post_intervention_complaints={payload.post_intervention_complaints}")
        try:
            series = json.loads(item.trend_series_json or "[]")
        except json.JSONDecodeError:
            series = []
        label = f"Post Update ({len(series) + 1})"
        series.append({"period": label, "complaints": payload.post_intervention_complaints})
        item.trend_series_json = json.dumps(series[-8:])

    item.updated_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
    db.refresh(item)
    analytics_cache.invalidate_prefix("analytics:")

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="INTERVENTION_UPDATED",
        resource_type="Intervention",
        resource_id=item.intervention_code,
        details="; ".join(changes) if changes else "Intervention metadata updated",
    )
    return _to_out(item)


@router.post("/generate")
def generate_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    existing_cluster_ids = {
        row[0] for row in db.query(Intervention.cluster_id).filter(Intervention.cluster_id.isnot(None)).all()
    }
    unlinked_clusters = [
        cl for cl in db.query(RootCauseCluster).all() if cl.id not in existing_cluster_ids
    ]
    if not unlinked_clusters:
        return {"created": 0, "message": "All active root-cause clusters already have intervention recommendations."}

    generated = build_interventions_from_clusters(unlinked_clusters)
    max_id = db.query(Intervention.id).order_by(Intervention.id.desc()).first()
    seq = (max_id[0] + 1) if max_id else 1
    for item in generated:
        item.intervention_code = f"INT-2026-{seq:03d}"
        item.status = "Recommended"
        item.post_intervention_complaints = None
        item.approved_by = None
        seq += 1

    db.add_all(generated)
    db.commit()
    analytics_cache.invalidate_prefix("analytics:")

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="AI_RECOMMENDATIONS_GENERATED",
        resource_type="Intervention",
        resource_id=f"+{len(generated)}",
        details=f"Generated {len(generated)} new AI preventive recommendations from root-cause clusters.",
    )
    return {"created": len(generated), "message": f"Generated {len(generated)} new recommendations."}
