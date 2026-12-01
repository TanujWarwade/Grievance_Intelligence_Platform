import csv
import io
import json

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Complaint, Intervention, RootCauseCluster, SystemSetting, User
from app.schemas import SettingUpdate
from app.security import (
    get_current_user,
    rate_limit_dependency,
    record_audit_log,
    require_roles,
    sanitize_csv_cell,
)

router = APIRouter(tags=["Governance & Reports"])


@router.get("/api/governance/audit-logs")
def list_audit_logs(
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(["state_admin", "district_officer", "governance_auditor"])),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    rows = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "actor_username": r.actor_username,
                "actor_role": r.actor_role,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "details": r.details,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@router.get("/api/governance/settings")
def get_settings(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return {
        "settings": [
            {
                "key": r.key,
                "value": r.value,
                "description": r.description,
                "updated_at": r.updated_at,
            }
            for r in rows
        ],
        "governance_principles": [
            "Citizen identities are protected using anonymized reference tokens and automatic PII scrubbing.",
            "All AI root-cause hypotheses, severity scores, and forecasts are explicitly labeled as model-generated.",
            "System never triggers automatic disciplinary action or penalties against citizens or officers.",
            "All state-changing analyst, officer, and administrator operations are recorded in immutable audit logs.",
            "Prototype analytics rely exclusively on synthetic Madhya Pradesh departmental data.",
        ],
    }


@router.patch("/api/governance/settings/{key}")
def update_setting(
    key: str,
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin"])),
):
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Setting key not found")

    if key == "duplicate_similarity_threshold":
        try:
            val = float(payload.value)
            if not (0.15 <= val <= 0.95):
                raise ValueError
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Threshold must be a float between 0.15 and 0.95") from exc
    elif key == "cluster_min_size":
        try:
            val = int(payload.value)
            if not (2 <= val <= 20):
                raise ValueError
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Cluster min size must be an integer between 2 and 20") from exc

    old_val = setting.value
    setting.value = payload.value.strip()
    db.commit()
    db.refresh(setting)

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="SETTINGS_UPDATED",
        resource_type="SystemSetting",
        resource_id=key,
        details=f"Updated '{key}' from '{old_val}' to '{setting.value}'.",
    )
    return {"key": setting.key, "value": setting.value, "description": setting.description}


@router.get(
    "/api/reports/export",
    dependencies=[Depends(rate_limit_dependency("report_export", 20, 60))],
)
def export_report(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    district: str | None = Query(default=None),
    department: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Complaint)
    if district:
        query = query.filter(Complaint.district == district)
    if department:
        query = query.filter(Complaint.department == department)
    rows = query.order_by(Complaint.submitted_at.desc()).all()

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="REPORT_EXPORTED",
        resource_type="Report",
        resource_id=format.upper(),
        details=f"Exported {len(rows)} anonymized grievance records in {format.upper()} format.",
    )

    if format == "json":
        payload = {
            "report_title": "Madhya Pradesh Grievance Root-Cause Intelligence Summary",
            "note": "Synthetic demonstration dataset; citizen identities anonymized.",
            "record_count": len(rows),
            "cluster_count": db.query(RootCauseCluster).count(),
            "intervention_count": db.query(Intervention).count(),
            "complaints": [
                {
                    "complaint_code": c.complaint_code,
                    "citizen_ref": c.citizen_ref,
                    "district": c.district,
                    "block_ward": c.block_ward,
                    "department": c.department,
                    "category": c.category,
                    "status": c.status,
                    "priority": c.priority,
                    "is_repeat": c.is_repeat,
                    "sentiment_label": c.sentiment_label,
                    "submitted_at": c.submitted_at.isoformat(),
                }
                for c in rows
            ],
        }
        return Response(
            content=json.dumps(payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=mp_grievance_report.json"},
        )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Complaint Code",
            "Anonymized Citizen Ref",
            "District",
            "Block/Ward",
            "Department",
            "Category",
            "Status",
            "Priority",
            "Repeat Flag",
            "Sentiment",
            "Submitted At",
        ]
    )
    for c in rows:
        writer.writerow(
            [
                sanitize_csv_cell(c.complaint_code),
                sanitize_csv_cell(c.citizen_ref),
                sanitize_csv_cell(c.district),
                sanitize_csv_cell(c.block_ward),
                sanitize_csv_cell(c.department),
                sanitize_csv_cell(c.category),
                sanitize_csv_cell(c.status),
                sanitize_csv_cell(c.priority),
                "Yes" if c.is_repeat else "No",
                sanitize_csv_cell(c.sentiment_label),
                c.submitted_at.strftime("%Y-%m-%d %H:%M"),
            ]
        )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=mp_grievance_report.csv"},
    )
