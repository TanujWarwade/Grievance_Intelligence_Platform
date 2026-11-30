import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.classifier import classifier_service
from app.ai.nlp import analyze_sentiment, detect_language, extract_keywords
from app.ai.root_cause import generate_root_cause_clusters
from app.ai.similarity import find_similar_complaints
from app.config import settings
from app.database import get_db
from app.models import Complaint, RootCauseCluster, SystemSetting, User
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ClusterVerificationUpdate,
    DuplicateCheckRequest,
    RootCauseClusterOut,
)
from app.security import get_current_user, record_audit_log, require_roles, scrub_pii

router = APIRouter(prefix="/api/ai", tags=["AI Intelligence"])


def _cluster_to_out(cl: RootCauseCluster) -> RootCauseClusterOut:
    return RootCauseClusterOut(
        id=cl.id,
        cluster_code=cl.cluster_code,
        title=cl.title,
        department=cl.department,
        category=cl.category,
        primary_district=cl.primary_district,
        affected_districts=json.loads(cl.affected_districts_json or "[]"),
        complaint_count=cl.complaint_count,
        repeat_count=cl.repeat_count,
        confidence_score=cl.confidence_score,
        hypothesis_summary=cl.hypothesis_summary,
        supporting_patterns=json.loads(cl.supporting_patterns_json or "[]"),
        sample_complaint_codes=json.loads(cl.sample_complaint_codes_json or "[]"),
        suggested_intervention=cl.suggested_intervention,
        verification_status=cl.verification_status,
        is_ai_generated=cl.is_ai_generated,
    )


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_complaint_text(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    scrubbed, pii_redacted = scrub_pii(payload.text)
    lang = detect_language(scrubbed)
    sent_label, sent_score = analyze_sentiment(scrubbed)
    keywords = extract_keywords(scrubbed)
    pred = classifier_service.predict(scrubbed, sent_label)

    threshold_setting = (
        db.query(SystemSetting)
        .filter(SystemSetting.key == "duplicate_similarity_threshold")
        .first()
    )
    threshold = payload.similarity_threshold or (
        float(threshold_setting.value) if threshold_setting else settings.DUPLICATE_SIMILARITY_THRESHOLD
    )

    existing = db.query(Complaint).all()
    is_dup, matches = find_similar_complaints(
        scrubbed,
        existing,
        district=payload.district,
        threshold=threshold,
        top_k=5,
    )

    return AnalyzeResponse(
        scrubbed_text=scrubbed,
        pii_redacted=pii_redacted,
        detected_language=lang,
        predicted_department=pred["predicted_department"],
        predicted_category=pred["predicted_category"],
        department_confidence=pred["confidence"],
        suggested_priority=pred["suggested_priority"],
        sentiment_label=sent_label,
        sentiment_score=sent_score,
        keywords=keywords,
        is_potential_duplicate=is_dup,
        duplicate_threshold_used=threshold,
        similar_complaints=matches,
    )


@router.post("/duplicates")
def check_duplicates(
    payload: DuplicateCheckRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    scrubbed, pii_redacted = scrub_pii(payload.text)
    existing = db.query(Complaint).all()
    is_dup, matches = find_similar_complaints(
        scrubbed,
        existing,
        district=payload.district,
        threshold=payload.threshold,
        top_k=payload.top_k,
    )
    return {
        "scrubbed_text": scrubbed,
        "pii_redacted": pii_redacted,
        "threshold": payload.threshold,
        "is_potential_duplicate": is_dup,
        "matches": matches,
        "ai_label": "Cosine Similarity Match (TF-IDF Bilingual) — Officer Verification Recommended",
    }


@router.get("/root-causes", response_model=list[RootCauseClusterOut])
def list_root_causes(
    department: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(RootCauseCluster)
    if department:
        query = query.filter(RootCauseCluster.department == department)
    rows = query.order_by(RootCauseCluster.repeat_count.desc(), RootCauseCluster.complaint_count.desc()).all()
    results = [_cluster_to_out(r) for r in rows]
    if district:
        results = [r for r in results if district in r.affected_districts or r.primary_district == district]
    return results


@router.patch("/root-causes/{cluster_id}/verify", response_model=RootCauseClusterOut)
def update_cluster_verification(
    cluster_id: int,
    payload: ClusterVerificationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    cl = db.query(RootCauseCluster).filter(RootCauseCluster.id == cluster_id).first()
    if not cl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Root cause cluster not found")

    old_status = cl.verification_status
    cl.verification_status = payload.verification_status
    db.commit()
    db.refresh(cl)

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="ROOT_CAUSE_VERIFICATION_UPDATED",
        resource_type="RootCauseCluster",
        resource_id=cl.cluster_code,
        details=f"Verification changed: '{old_status}' -> '{cl.verification_status}'",
    )
    return _cluster_to_out(cl)


@router.post("/recompute")
def recompute_ai_clusters(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["state_admin", "district_officer", "department_analyst"])),
):
    min_size_setting = db.query(SystemSetting).filter(SystemSetting.key == "cluster_min_size").first()
    min_size = int(min_size_setting.value) if min_size_setting else settings.CLUSTER_MIN_SIZE

    all_complaints = db.query(Complaint).order_by(Complaint.id.asc()).all()
    for comp in all_complaints:
        comp.cluster_id = None
    db.commit()

    db.query(RootCauseCluster).delete()
    db.commit()

    clusters, comp_to_cluster = generate_root_cause_clusters(all_complaints, min_cluster_size=min_size)
    db.add_all(clusters)
    db.commit()

    persisted = db.query(RootCauseCluster).order_by(RootCauseCluster.id.asc()).all()
    for comp in all_complaints:
        c_idx = comp_to_cluster.get(comp.id)
        if c_idx is not None and c_idx < len(persisted):
            comp.cluster_id = persisted[c_idx].id
    db.commit()

    record_audit_log(
        db,
        actor_username=current_user.username,
        actor_role=current_user.role,
        action="AI_CLUSTERS_RECOMPUTED",
        resource_type="RootCauseCluster",
        resource_id=f"{len(persisted)}-CLUSTERS",
        details=f"Recomputed {len(persisted)} root-cause clusters across {len(all_complaints)} grievances.",
    )
    return {
        "recomputed": True,
        "cluster_count": len(persisted),
        "complaints_analyzed": len(all_complaints),
    }
