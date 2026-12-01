import hashlib
import time

import pytest
from fastapi import HTTPException

from app.ai.classifier import classifier_service
from app.ai.nlp import analyze_sentiment, detect_language, extract_keywords, normalize_bilingual_text
from app.cache import TTLCache
from app.models import User
from app.security import (
    SlidingWindowRateLimiter,
    create_access_token,
    decode_access_token,
    hash_password,
    sanitize_csv_cell,
    scrub_pii,
    verify_password,
)


def test_bilingual_nlp_detection_sentiment_and_keywords():
    assert detect_language("पिछले पांच दिनों से नल में गंदा पानी आ रहा है") == "hi"
    assert detect_language("Transformer burnt out in Ward 4 causing power outage") == "en"
    assert detect_language("bijli nahi aa rahi hai subah se paani bhi band hai") == "mixed"

    label, score = analyze_sentiment("Severe water contamination and emergency hospital crisis")
    assert label in ("Urgent", "Negative")
    assert score < 0

    norm = normalize_bilingual_text("नल में गंदा पानी आ रहा है")
    assert "water" in norm or "tap" in norm or "contaminated" in norm

    kws = extract_keywords("Drinking water pipeline leakage in Kolar Bhopal", top_k=5)
    assert len(kws) >= 2


def test_classifier_predicts_core_departments():
    water = classifier_service.predict("Drinking water pipeline burst and muddy tap water supply", "Negative")
    assert water["predicted_department"] == "Public Health Engineering (Drinking Water)"
    assert 0.0 < water["confidence"] <= 1.0

    power = classifier_service.predict("Distribution transformer burnt and unscheduled power outage", "Negative")
    assert power["predicted_department"] == "Energy (Electricity)"


def test_password_hashing_salted_and_legacy_compatible():
    h1 = hash_password("Secret@2026")
    h2 = hash_password("Secret@2026")
    assert "$" in h1
    assert h1 != h2
    assert verify_password("Secret@2026", h1) is True
    assert verify_password("WrongPass", h1) is False

    # Backward compatibility with legacy static-salt format
    legacy_hash = hashlib.pbkdf2_hmac(
        "sha256",
        b"MpGov@2026",
        b"mp-grievance-salt-2026",
        120_000,
    ).hex()
    assert verify_password("MpGov@2026", legacy_hash) is True


def test_token_tampering_and_pii_and_csv_sanitization():
    user = User(id=1, username="tester", full_name="Test", email="t@mp.gov.in", hashed_password="x", role="state_admin")
    token = create_access_token(user)
    payload = decode_access_token(token)
    assert payload["sub"] == "tester"

    tampered = token[:-4] + "abcd"
    with pytest.raises(HTTPException) as exc:
        decode_access_token(tampered)
    assert exc.value.status_code == 401

    redacted, found = scrub_pii("Call 9876543210 or email citizen@example.com id 1234 5678 9012")
    assert found is True
    assert "[REDACTED-PHONE]" in redacted
    assert "[REDACTED-EMAIL]" in redacted
    assert "[REDACTED-ID]" in redacted

    assert sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("Bhopal") == "Bhopal"


def test_ttl_cache_and_rate_limiter():
    cache = TTLCache(default_ttl_seconds=5.0)
    calls = {"n": 0}

    def loader():
        calls["n"] += 1
        return {"val": calls["n"]}

    assert cache.get_or_set("k1", loader)["val"] == 1
    assert cache.get_or_set("k1", loader)["val"] == 1
    cache.invalidate_prefix("k1")
    assert cache.get_or_set("k1", loader)["val"] == 2

    limiter = SlidingWindowRateLimiter()
    limiter.check("login:127.0.0.1", max_requests=2, window_seconds=60)
    limiter.check("login:127.0.0.1", max_requests=2, window_seconds=60)
    with pytest.raises(HTTPException) as exc:
        limiter.check("login:127.0.0.1", max_requests=2, window_seconds=60)
    assert exc.value.status_code == 429
    assert time.monotonic() > 0
