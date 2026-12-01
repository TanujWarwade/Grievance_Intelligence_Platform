import base64
import hashlib
import hmac
import json
import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Iterable
from threading import Lock

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.cache import create_redis_client
from app.config import settings
from app.database import get_db
from app.models import AuditLog, SystemSetting, User

logger = logging.getLogger("mp_grievance_api.security")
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


_LEGACY_SALT = "mp-grievance-salt-2026"


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 using a per-user random salt."""
    actual_salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"{actual_salt}${digest}"


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify password against salted hash (with backward compatibility for legacy seeded hashes)."""
    if "$" in hashed_password:
        salt, stored_digest = hashed_password.split("$", 1)
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        ).hex()
        return hmac.compare_digest(candidate, stored_digest)
    legacy = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        _LEGACY_SALT.encode("utf-8"),
        120_000,
    ).hex()
    return hmac.compare_digest(legacy, hashed_password)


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
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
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


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula injection characters (=, +, -, @, tab, CR) in CSV exports."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def get_duplicate_threshold(db: Session, override: float | None = None) -> float:
    """Read configured duplicate similarity threshold or return the override/default."""
    if override is not None:
        return float(override)
    row = (
        db.query(SystemSetting)
        .filter(SystemSetting.key == "duplicate_similarity_threshold")
        .first()
    )
    if row:
        try:
            return float(row.value)
        except ValueError:
            pass
    return settings.DUPLICATE_SIMILARITY_THRESHOLD


class SlidingWindowRateLimiter:
    """Distributed Redis-backed sliding-window rate limiter with in-memory fallback."""

    def __init__(self, use_redis: bool = True) -> None:
        self._lock = Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._redis = create_redis_client() if use_redis else None

    def set_redis_client(self, client) -> None:
        with self._lock:
            self._redis = client

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        if self._redis is not None:
            try:
                now_ms = int(time.time() * 1000)
                cutoff_ms = now_ms - window_seconds * 1000
                redis_key = f"mp_rl:{key}"
                pipe = self._redis.pipeline()
                pipe.zremrangebyscore(redis_key, 0, cutoff_ms)
                pipe.zcard(redis_key)
                _, current_count = pipe.execute()
                if int(current_count) >= max_requests:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded. Please wait before retrying.",
                    )
                member = f"{now_ms}:{uuid.uuid4().hex[:8]}"
                pipe2 = self._redis.pipeline()
                pipe2.zadd(redis_key, {member: now_ms})
                pipe2.expire(redis_key, window_seconds + 1)
                pipe2.execute()
                return
            except HTTPException:
                raise
            except Exception as exc:
                logger.warning("Redis rate limit failed (%s); falling back to in-memory limiter", exc)

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                )
            bucket.append(now)

    def reset(self) -> None:
        if self._redis is not None:
            try:
                keys = list(self._redis.scan_iter(match="mp_rl:*", count=200))
                if keys:
                    self._redis.delete(*keys)
            except Exception as exc:
                logger.warning("Redis rate limit reset failed (%s)", exc)
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def rate_limit_dependency(scope: str, max_requests: int, window_seconds: int):
    def _dep(request: Request) -> None:
        forwarded_for = request.headers.get("x-forwarded-for", "")
        if forwarded_for:
            client_host = forwarded_for.split(",")[0].strip()
        else:
            client_host = request.client.host if request.client else "unknown"
        rate_limiter.check(f"{scope}:{client_host}", max_requests, window_seconds)

    return _dep


def record_audit_log(
    db: Session,
    actor_username: str,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str | None,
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
