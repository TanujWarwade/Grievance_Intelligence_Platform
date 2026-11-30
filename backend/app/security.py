import base64
import hashlib
import hmac
import json
import re
import time
from typing import Iterable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import AuditLog, User

bearer_scheme = HTTPBearer(auto_error=False)


ROLE_PERMISSIONS = {
    "state_admin": {
        "label": "State Nodal Officer / Admin",
        "can_edit_complaints": True,
        "can_delete_complaints": True,
        "can_run_ai": True,
        "can_approve_interventions": True,
        "can_edit_settings": True,
        "can_view_audit": True,
    },
    "district_officer": {
        "label": "District Collector / Nodal Officer",
        "can_edit_complaints": True,
        "can_delete_complaints": False,
        "can_run_ai": True,
        "can_approve_interventions": True,
        "can_edit_settings": False,
        "can_view_audit": True,
    },
    "department_analyst": {
        "label": "Department AI & Policy Analyst",
        "can_edit_complaints": True,
        "can_delete_complaints": False,
        "can_run_ai": True,
        "can_approve_interventions": False,
        "can_edit_settings": False,
        "can_view_audit": False,
    },
    "governance_auditor": {
        "label": "Governance & Compliance Auditor",
        "can_edit_complaints": False,
        "can_delete_complaints": False,
        "can_run_ai": False,
        "can_approve_interventions": False,
        "can_edit_settings": False,
        "can_view_audit": True,
    },
}


def hash_password(password: str) -> str:
    salt = "mp-grievance-salt-2026"
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()


def verify_password(password: str, hashed_password: str) -> bool:
    return hmac.compare_digest(hash_password(password), hashed_password)


def create_access_token(user: User) -> str:
    payload = {
        "sub": user.username,
        "role": user.role,
        "exp": int(time.time()) + settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")
    sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        b64.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{b64}.{sig}"


def decode_access_token(token: str) -> dict:
    try:
        b64, sig = token.split(".", 1)
        expected_sig = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            b64.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            raise ValueError("Invalid token signature")
        padding = "=" * ((4 - len(b64) % 4) % 4)
        payload = json.loads(base64.urlsafe_b64decode(b64 + padding).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_access_token(credentials.credentials)
    username = payload.get("sub")
    user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive",
        )
    return user


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Role '{current_user.role}' is not authorized for this action. "
                    f"Required roles: {', '.join(sorted(allowed))}"
                ),
            )
        return current_user

    return _dependency


_PHONE_RE = re.compile(r"\b(?:\+91[\-\s]?)?[6-9]\d{9}\b")
_AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def scrub_pii(text: str) -> tuple[str, bool]:
    """Redact phone numbers, Aadhaar-like 12-digit IDs, and emails to protect citizen identity."""
    redacted = text
    redacted, n1 = _PHONE_RE.subn("[REDACTED-PHONE]", redacted)
    redacted, n2 = _AADHAAR_RE.subn("[REDACTED-ID]", redacted)
    redacted, n3 = _EMAIL_RE.subn("[REDACTED-EMAIL]", redacted)
    return redacted, (n1 + n2 + n3) > 0


def record_audit_log(
    db: Session,
    actor_username: str,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: Optional[str],
    details: str,
) -> None:
    log = AuditLog(
        actor_username=actor_username,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
    )
    db.add(log)
    db.commit()
