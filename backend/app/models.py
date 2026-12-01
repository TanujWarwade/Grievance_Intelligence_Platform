from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    role = Column(String(40), nullable=False, index=True)
    assigned_district = Column(String(80), nullable=True)
    assigned_department = Column(String(120), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class RootCauseCluster(Base):
    __tablename__ = "root_cause_clusters"

    id = Column(Integer, primary_key=True, index=True)
    cluster_code = Column(String(32), unique=True, nullable=False, index=True)
    title = Column(String(240), nullable=False)
    department = Column(String(120), nullable=False, index=True)
    category = Column(String(120), nullable=False)
    primary_district = Column(String(80), nullable=False, index=True)
    affected_districts_json = Column(Text, nullable=False, default="[]")
    complaint_count = Column(Integer, nullable=False, default=0)
    repeat_count = Column(Integer, nullable=False, default=0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    hypothesis_summary = Column(Text, nullable=False)
    supporting_patterns_json = Column(Text, nullable=False, default="[]")
    sample_complaint_codes_json = Column(Text, nullable=False, default="[]")
    suggested_intervention = Column(Text, nullable=False)
    verification_status = Column(
        String(64),
        nullable=False,
        default="AI Hypothesis - Requires Officer Verification",
    )
    is_ai_generated = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    complaints = relationship("Complaint", back_populates="cluster")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    complaint_code = Column(String(32), unique=True, nullable=False, index=True)
    citizen_ref = Column(String(32), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    language = Column(String(16), nullable=False, default="en")
    district = Column(String(80), nullable=False, index=True)
    block_ward = Column(String(120), nullable=False, default="Central Block")
    department = Column(String(120), nullable=False, index=True)
    category = Column(String(120), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="Pending", index=True)
    priority = Column(String(24), nullable=False, default="Medium", index=True)
    is_repeat = Column(Boolean, default=False, nullable=False, index=True)
    duplicate_of_code = Column(String(32), nullable=True)
    similarity_score = Column(Float, nullable=True)
    sentiment_label = Column(String(24), nullable=False, default="Negative")
    sentiment_score = Column(Float, nullable=False, default=-0.35)
    ai_predicted_department = Column(String(120), nullable=True)
    ai_predicted_category = Column(String(120), nullable=True)
    ai_confidence = Column(Float, nullable=True)
    keywords_json = Column(Text, nullable=False, default="[]")
    cluster_id = Column(Integer, ForeignKey("root_cause_clusters.id"), nullable=True, index=True)
    submitted_at = Column(DateTime, default=utc_now, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    cluster = relationship("RootCauseCluster", back_populates="complaints")

    __table_args__ = (
        Index("ix_complaints_district_dept", "district", "department"),
        Index("ix_complaints_status_priority", "status", "priority"),
        Index("ix_complaints_dept_cat", "department", "category"),
        Index("ix_complaints_district_status", "district", "status"),
    )


class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(Integer, primary_key=True, index=True)
    intervention_code = Column(String(32), unique=True, nullable=False, index=True)
    cluster_id = Column(Integer, ForeignKey("root_cause_clusters.id"), nullable=True, index=True)
    title = Column(String(220), nullable=False)
    problem_statement = Column(Text, nullable=False)
    possible_root_cause = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    district = Column(String(80), nullable=False, index=True)
    department = Column(String(120), nullable=False, index=True)
    assigned_officer_role = Column(String(80), nullable=False, default="District Nodal Officer")
    status = Column(String(32), nullable=False, default="Recommended", index=True)
    priority = Column(String(24), nullable=False, default="High")
    ai_confidence = Column(Float, nullable=False, default=0.78)
    is_ai_generated = Column(Boolean, default=True, nullable=False)
    baseline_monthly_complaints = Column(Integer, nullable=False, default=12)
    post_intervention_complaints = Column(Integer, nullable=True)
    impact_notes = Column(Text, nullable=False, default="")
    trend_series_json = Column(Text, nullable=False, default="[]")
    approved_by = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_username = Column(String(64), nullable=False, index=True)
    actor_role = Column(String(40), nullable=False)
    action = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=True)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(80), primary_key=True)
    value = Column(String(256), nullable=False)
    description = Column(String(256), nullable=False, default="")
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)
