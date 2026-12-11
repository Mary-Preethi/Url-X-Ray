from __future__ import annotations

import hashlib
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SENSITIVE_PARAM_KEYS = frozenset({
    "token",
    "auth",
    "key",
    "api_key",
    "apikey",
    "secret",
    "password",
    "passwd",
    "pwd",
    "session",
    "sid",
    "sig",
    "signature",
    "code",
    "jwt",
    "bearer",
    "access_token",
    "refresh_token",
    "id_token",
    "credential",
    "credentials",
    "private",
    "oob",
    "state",
    "nonce",
    "client_secret",
})


@dataclass(frozen=True)
class RedactedURLResult:
    redacted_url: str
    url_sha256: str
    param_names: list[str]
    sensitive_params_redacted: list[str]
    had_embedded_credentials: bool


def _is_sensitive_key(key: str) -> bool:
    lowered = key.strip().lower()
    if lowered in SENSITIVE_PARAM_KEYS:
        return True
    return any(marker in lowered for marker in ("token", "secret", "password", "passwd", "api_key", "apikey", "auth"))


def redact_url(raw_url: str) -> RedactedURLResult:
    """Redact embedded credentials and sensitive query parameter values without altering structure."""
    trimmed = raw_url.strip()
    url_hash = hashlib.sha256(trimmed.encode("utf-8", errors="replace")).hexdigest()

    try:
        parts = urlsplit(trimmed)
    except ValueError:
        return RedactedURLResult(
            redacted_url="[INVALID_URL_REDACTED]",
            url_sha256=url_hash,
            param_names=[],
            sensitive_params_redacted=[],
            had_embedded_credentials="@" in trimmed,
        )

    had_creds = bool(parts.username or parts.password)
    netloc = parts.netloc
    if "@" in netloc:
        _, host_part = netloc.rsplit("@", 1)
        netloc = f"[CREDENTIALS_REDACTED]@{host_part}"

    param_names: list[str] = []
    redacted_keys: list[str] = []
    masked_pairs: list[tuple[str, str]] = []

    if parts.query:
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            param_names.append(key)
            if _is_sensitive_key(key):
                redacted_keys.append(key)
                masked_pairs.append((key, "[REDACTED]"))
            else:
                masked_pairs.append((key, value))
        query_str = urlencode(masked_pairs, doseq=True)
    else:
        query_str = ""

    # Fragments can also contain OAuth tokens (e.g. #access_token=...)
    fragment = "[FRAGMENT_REDACTED]" if parts.fragment and "=" in parts.fragment else parts.fragment

    rebuilt = urlunsplit((parts.scheme, netloc, parts.path, query_str, fragment))
    return RedactedURLResult(
        redacted_url=rebuilt,
        url_sha256=url_hash,
        param_names=param_names,
        sensitive_params_redacted=sorted(set(redacted_keys)),
        had_embedded_credentials=had_creds,
    )


def redact_url_string(raw_url: str) -> str:
    return redact_url(raw_url).redacted_url
