from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


ALLOWED_STATUSES = ("Pending", "In Progress", "Resolved", "Escalated")
ALLOWED_PRIORITIES = ("Critical", "High", "Medium", "Low")
ALLOWED_INTERVENTION_STATUSES = ("Recommended", "Approved", "In Progress", "Completed", "Deferred")


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    email: str
    role: str
    assigned_district: Optional[str] = None
    assigned_department: Optional[str] = None
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=4000)
    district: str = Field(..., min_length=2, max_length=80)
    block_ward: str = Field(default="Urban Ward 1", max_length=120)
    department: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=120)
    priority: Optional[Literal["Critical", "High", "Medium", "Low"]] = None
    status: Literal["Pending", "In Progress", "Resolved", "Escalated"] = "Pending"


class ComplaintUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=5, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=4000)
    district: Optional[str] = Field(default=None, min_length=2, max_length=80)
    block_ward: Optional[str] = Field(default=None, max_length=120)
    department: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=120)
    status: Optional[Literal["Pending", "In Progress", "Resolved", "Escalated"]] = None
    priority: Optional[Literal["Critical", "High", "Medium", "Low"]] = None
    is_repeat: Optional[bool] = None


class ComplaintOut(BaseModel):
    id: int
    complaint_code: str
    citizen_ref: str
    title: str
    description: str
    language: str
    district: str
    block_ward: str
    department: str
    category: str
    status: str
    priority: str
    is_repeat: bool
    duplicate_of_code: Optional[str] = None
    similarity_score: Optional[float] = None
    sentiment_label: str
    sentiment_score: float
    ai_predicted_department: Optional[str] = None
    ai_predicted_category: Optional[str] = None
    ai_confidence: Optional[float] = None
    keywords: list[str] = []
    cluster_id: Optional[int] = None
    submitted_at: datetime
    resolved_at: Optional[datetime] = None


class PaginatedComplaints(BaseModel):
    items: list[ComplaintOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=6, max_length=4000)
    district: Optional[str] = Field(default=None, max_length=80)
    similarity_threshold: Optional[float] = Field(default=None, ge=0.1, le=0.99)

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 6:
            raise ValueError("Complaint text must contain at least 6 non-whitespace characters.")
        return cleaned


class SimilarComplaintMatch(BaseModel):
    complaint_code: str
    title: str
    district: str
    department: str
    category: str
    status: str
    similarity: float
    submitted_at: datetime


class AnalyzeResponse(BaseModel):
    scrubbed_text: str
    pii_redacted: bool
    detected_language: str
    predicted_department: str
    predicted_category: str
    department_confidence: float
    suggested_priority: str
    sentiment_label: str
    sentiment_score: float
    keywords: list[str]
    is_potential_duplicate: bool
    duplicate_threshold_used: float
    similar_complaints: list[SimilarComplaintMatch]
    ai_label: str = "AI-Generated Classification & Similarity Estimate — Verify Before Action"


class DuplicateCheckRequest(BaseModel):
    text: str = Field(..., min_length=6, max_length=4000)
    district: Optional[str] = None
    threshold: float = Field(default=0.42, ge=0.15, le=0.95)
    top_k: int = Field(default=5, ge=1, le=20)


class RootCauseClusterOut(BaseModel):
    id: int
    cluster_code: str
    title: str
    department: str
    category: str
    primary_district: str
    affected_districts: list[str]
    complaint_count: int
    repeat_count: int
    confidence_score: float
    hypothesis_summary: str
    supporting_patterns: list[str]
    sample_complaint_codes: list[str]
    suggested_intervention: str
    verification_status: str
    is_ai_generated: bool = True
    disclaimer: str = (
        "Model-generated hypothesis derived from historical grievance patterns. "
        "Requires field officer verification; not an established causal fact."
    )


class ClusterVerificationUpdate(BaseModel):
    verification_status: Literal[
        "AI Hypothesis - Requires Officer Verification",
        "Needs Field Inspection",
        "Verified by Officer",
    ]


class InterventionCreate(BaseModel):
    cluster_id: Optional[int] = None
    title: str = Field(..., min_length=5, max_length=220)
    problem_statement: str = Field(..., min_length=10, max_length=2000)
    possible_root_cause: str = Field(..., min_length=10, max_length=2000)
    recommended_action: str = Field(..., min_length=10, max_length=2000)
    district: str = Field(..., min_length=2, max_length=80)
    department: str = Field(..., min_length=2, max_length=120)
    assigned_officer_role: str = Field(default="District Nodal Officer", max_length=80)
    priority: Literal["Critical", "High", "Medium"] = "High"


class InterventionUpdate(BaseModel):
    status: Optional[Literal["Recommended", "Approved", "In Progress", "Completed", "Deferred"]] = None
    post_intervention_complaints: Optional[int] = Field(default=None, ge=0)
    impact_notes: Optional[str] = Field(default=None, max_length=2000)
    assigned_officer_role: Optional[str] = Field(default=None, max_length=80)


class InterventionOut(BaseModel):
    id: int
    intervention_code: str
    cluster_id: Optional[int] = None
    title: str
    problem_statement: str
    possible_root_cause: str
    recommended_action: str
    district: str
    department: str
    assigned_officer_role: str
    status: str
    priority: str
    ai_confidence: float
    is_ai_generated: bool
    baseline_monthly_complaints: int
    post_intervention_complaints: Optional[int] = None
    impact_notes: str
    trend_series: list[dict[str, Any]]
    approved_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class SettingUpdate(BaseModel):
    value: str = Field(..., min_length=1, max_length=256)
