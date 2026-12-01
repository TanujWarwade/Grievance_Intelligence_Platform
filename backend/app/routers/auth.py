from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.security import (
    ROLE_PERMISSIONS,
    create_access_token,
    get_current_user,
    rate_limit_dependency,
    record_audit_log,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit_dependency("auth_login", 30, 60))],
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    token = create_access_token(user)
    record_audit_log(
        db,
        actor_username=user.username,
        actor_role=user.role,
        action="USER_LOGIN",
        resource_type="Session",
        resource_id=str(user.id),
        details=f"Authenticated session started for role '{user.role}'.",
    )
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            username=user.username,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            assigned_district=user.assigned_district,
            assigned_department=user.assigned_department,
            is_active=user.is_active,
        ),
    )


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "user": UserOut(
            id=current_user.id,
            username=current_user.username,
            full_name=current_user.full_name,
            email=current_user.email,
            role=current_user.role,
            assigned_district=current_user.assigned_district,
            assigned_department=current_user.assigned_department,
            is_active=current_user.is_active,
        ),
        "permissions": ROLE_PERMISSIONS.get(current_user.role, {}),
    }


@router.get("/demo-accounts")
def list_demo_accounts():
    """Public metadata of synthetic demo roles; passwords are hidden in production unless explicitly enabled."""
    expose_passwords = settings.ENVIRONMENT != "production" or settings.EXPOSE_DEMO_PASSWORDS
    accounts = [
        {
            "username": "state.nodal",
            "role": "state_admin",
            "label": "State Nodal Officer (Admin)",
            "scope": "All MP Districts • Full Access",
        },
        {
            "username": "collector.bhopal",
            "role": "district_officer",
            "label": "District Collector (Bhopal)",
            "scope": "District Governance & Interventions",
        },
        {
            "username": "analyst.phe",
            "role": "department_analyst",
            "label": "Department AI Analyst",
            "scope": "AI Analysis, Clustering & Complaints",
        },
        {
            "username": "auditor.gov",
            "role": "governance_auditor",
            "label": "Governance & Audit Reviewer",
            "scope": "Read-Only + Audit Logs & Reports",
        },
    ]
    if expose_passwords:
        demo_map = {
            "state.nodal": "MpGov@2026",
            "collector.bhopal": "Bhopal@2026",
            "analyst.phe": "Analyst@2026",
            "auditor.gov": "Audit@2026",
        }
        for acct in accounts:
            acct["demo_pass"] = demo_map[acct["username"]]
    return {"accounts": accounts, "passwords_exposed": expose_passwords}
