import logging

from fastapi.testclient import TestClient

from app.core.logging import PrivacyRedactingFilter
from app.main import app
from app.security.url_redactor import redact_url


def test_health_endpoint_and_security_headers():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "URL X-RAY"
    assert "google_safe_browsing" in body["integrations"]
    assert "gemini_ai" in body["integrations"]
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "no-referrer"


def test_url_redactor_masks_sensitive_params_and_credentials():
    raw = "https://alice:supersecret@example.com/reset?token=abc123&utm_source=email&sig=deadbeef#access_token=xyz"
    res = redact_url(raw)
    assert "supersecret" not in res.redacted_url
    assert "alice" not in res.redacted_url
    assert "abc123" not in res.redacted_url
    assert "deadbeef" not in res.redacted_url
    assert "xyz" not in res.redacted_url
    assert "[CREDENTIALS_REDACTED]" in res.redacted_url
    assert "utm_source=email" in res.redacted_url
    assert res.had_embedded_credentials is True
    assert set(res.sensitive_params_redacted) == {"token", "sig"}
    assert len(res.url_sha256) == 64


def test_log_filter_redacts_urls_in_messages():
    filt = PrivacyRedactingFilter()
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Scanning https://example.com/cb?auth=secret99&page=1",
        args=(),
        exc_info=None,
    )
    assert filt.filter(record) is True
    assert "secret99" not in record.msg
    assert "page=1" in record.msg
