import json
import math
import random
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.ai.classifier import classifier_service
from app.ai.nlp import DEPARTMENTS, MP_DISTRICTS, analyze_sentiment, detect_language, extract_keywords
from app.ai.similarity import find_similar_complaints
from app.config import settings
from app.database import get_db
from app.models import Complaint, SystemSetting, User
from app.schemas import ComplaintCreate, ComplaintOut, ComplaintUpdate, PaginatedComplaints
from app.security import get_current_user, record_audit_log, require_roles, scrub_pii

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def _to_out(c: Complaint) -> ComplaintOut:
    try:
        keywords = json.loads(c.keywords_json) if c.keywords_json else []
    except json.JSONDecodeError:
        keywords = []
    return ComplaintOut(
        id=c.id,
        complaint_code=c.complaint_code,
        citizen_ref=c.citizen_ref,
        title=c.title,
        description=c.description,
        language=c.language,
        district=c.district,
        block_ward=c.block_ward,
        department=c.department,
        category=c.category,
        status=c.status,
        priority=c.priority,
        is_repeat=c.is_repeat,
        duplicate_of_code=c.duplicate_of_code,
        similarity_score=c.similarity_score,
        sentiment_label=c.sentiment_label,
        sentiment_score=c.sentiment_score,
        ai_predicted_department=c.ai_predicted_department,
        ai_predicted_category=c.ai_predicted_category,
        ai_confidence=c.ai_confidence,
        keywords=keywords,
        cluster_id=c.cluster_id,
        submitted_at=c.submitted_at,
        resolved_at=c.resolved_at,
    )


@router.get("/meta")
def get_complaints_meta(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    categories = sorted(
        {row[0] for row in db.query(Complaint.category).distinct().all() if row[0]}
    )
    return {
        "districts": sorted(MP_DISTRICTS.keys()),
        "departments": DEPARTMENTS,
        "categories": categories,
        "statuses": ["Pending", "In Progress", "Resolved", "Escalated"],
        "priorities": ["Critical", "High", "Medium", "Low"],
    }


@router.get("", response_model=PaginatedComplaints)
def list_complaints(
    q: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    is_repeat: Optional[bool] = Query(default=None),
    language: Optional[str] = Query(default=None),
    sort_by: str = Query(default="submitted_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Complaint)

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Complaint.complaint_code.ilike(term),
                Complaint.title.ilike(term),
                Complaint.description.ilike(term),
                Complaint.district.ilike(term),
                Complaint.category.ilike(term),
                Complaint.block_ward.ilike(term),
            )
        )
    if district:
        query = query.filter(Complaint.district == district)
    if department:
        query = query.filter(Complaint.department == department)
    if category:
        query = query.filter(Complaint.category == category)
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if priority:
        query = query.filter(Complaint.priority == priority)
    if is_repeat is not None:
        query = query.filter(Complaint.is_repeat.is_(is_repeat))
    if language:
        query = query.filter(Complaint.language == language)

    sort_columns = {
        "submitted_at": Complaint.submitted_at,
        "priority": Complaint.priority,
        "status": Complaint.status,
        "district": Complaint.district,
        "department": Complaint.department,
        "complaint_code": Complaint.complaint_code,
    }
    sort_col = sort_columns.get(sort_by, Complaint.submitted_at)
    order_fn = asc if sort_dir.lower() == "asc" else desc

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    rows = (
        query.order_by(order_fn(sort_col), desc(Complaint.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedComplaints(
        items=[_to_out(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    row = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    return _to_out(row)


@router.post("", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
def create_complaint(
    payload: ComplaintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    if payload.district not in MP_DISTRICTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown Madhya Pradesh district '{payload.district}'.",
        )

    scrubbed_title, _ = scrub_pii(payload.title.strip())
    scrubbed_desc, pii_found = scrub_pii(payload.description.strip())
    combined_text = f"{scrubbed_title} {scrubbed_desc}"

    lang = detect_language(combined_text)
    sent_label, sent_score = analyze_sentiment(combined_text)
    keywords = extract_keywords(combined_text)
    pred = classifier_service.predict(combined_text, sent_label)

    # Read configured duplicate threshold
    threshold_setting = (
        db.query(SystemSetting)
        .filter(SystemSetting.key == "duplicate_similarity_threshold")
        .first()
    )
    threshold = float(threshold_setting.value) if threshold_setting else settings.DUPLICATE_SIMILARITY_THRESHOLD

    existing = db.query(Complaint).all()
    is_dup, matches = find_similar_complaints(
        combined_text, existing, district=payload.district, threshold=threshold, top_k=3
    )

    top_match = matches[0] if matches else None
    dup_code = top_match["complaint_code"] if is_dup and top_match else None
    sim_score = top_match["similarity"] if top_match else None

    max_id = db.query(Complaint.id).order_by(Complaint.id.desc()).first()
    next_num = (max_id[0] + 1) if max_id else 1
    code = f"MP-2026-{next_num:04d}"
    anon_ref = f"CIT-SYNTH-{random.randint(2000, 9999)}"
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    comp = Complaint(
        complaint_code=code,
        citizen_ref=anon_ref,
        title=scrubbed_title,
        description=scrubbed_desc,
        language=lang,
        district=payload.district,
        block_ward=payload.block_ward.strip() or "Central Block",
        department=payload.department or pred["predicted_department"],
        category=payload.category or pred["predicted_category"],
        status=payload.status,
        priority=payload.priority or pred["suggested_priority"],
        is_repeat=is_dup,
        duplicate_of_code=dup_code,
        similarity_score=sim_score,
        sentiment_label=sent_label,
        sentiment_score=sent_score,
        ai_predicted_department=pred["predicted_department"],
        ai_predicted_category=pred["predicted_category"],
        ai_confidence=pred["confidence"],
        keywords_json=json.dumps(keywords, ensure_ascii=False),
        submitted_at=now,
        resolved_at=now if payload.status == "Resolved" else None,
        updated_at=now,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="COMPLAINT_CREATED",
        resource_type="Complaint",
        resource_id=comp.complaint_code,
        details=(
            f"Logged complaint in {comp.district} ({comp.department}). "
            f"PII redacted={pii_found}, AI repeat flag={is_dup}."
        ),
    )
    return _to_out(comp)


@router.patch("/{complaint_id}", response_model=ComplaintOut)
def update_complaint(
    complaint_id: int,
    payload: ComplaintUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    comp = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    changes = []
    update_data = payload.model_dump(exclude_unset=True)
    if "district" in update_data and update_data["district"] not in MP_DISTRICTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid district")

    for field, val in update_data.items():
        if field in ("title", "description") and isinstance(val, str):
            val, _ = scrub_pii(val.strip())
        old_val = getattr(comp, field)
        if old_val != val:
            setattr(comp, field, val)
            changes.append(f"{field}: {old_val} -> {val}")

    if update_data.get("status") == "Resolved" and comp.resolved_at is None:
        comp.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    elif "status" in update_data and update_data["status"] != "Resolved":
        comp.resolved_at = None

    comp.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(comp)

    if changes:
        record_audit_log(
            db,
            actor_username=current_user.username,
            actor_role=current_user.role,
            action="COMPLAINT_UPDATED",
            resource_type="Complaint",
            resource_id=comp.complaint_code,
            details="; ".join(changes),
        )
    return _to_out(comp)


@router.delete("/{complaint_id}", status_code=status.HTTP_200_OK)
def delete_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin"])),
):
    comp = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    code = comp.complaint_code
    db.delete(comp)
    db.commit()

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="COMPLAINT_DELETED",
        resource_type="Complaint",
        resource_id=code,
        details=f"Deleted complaint record {code} by State Nodal Officer.",
    )
    return {"deleted": True, "complaint_code": code}
