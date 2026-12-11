from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import idna

from app.security.ip_guard import parse_ip_literal
from app.security.url_redactor import RedactedURLResult, redact_url

MAX_URL_LENGTH = 2048
_HOSTNAME_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.IGNORECASE)
_CONTROL_OR_SPACE_RE = re.compile(r"[\s\x00-\x1f\x7f]")


class URLValidationError(ValueError):
    """Raised when a submitted URL fails syntax or security policy validation."""


@dataclass(frozen=True)
class ValidatedURL:
    ephemeral_target_url: str
    redacted_submitted_url: str
    redacted_normalized_url: str
    url_sha256: str
    sensitive_params_redacted: list[str]
    scheme: str
    ascii_hostname: str
    unicode_hostname: str
    port: int | None
    path: str
    query_param_names: list[str]
    fragment_present: bool
    is_ip_literal: bool
    ip_version: int | None
    is_punycode: bool
    subdomain_count: int
    unusual_port: bool
    suspicious_encoding: bool
    structural_notes: list[str] = field(default_factory=list)


def _decode_idna_pair(raw_host: str) -> tuple[str, str, bool]:
    stripped = raw_host.strip().rstrip(".").lower()
    if not stripped:
        raise URLValidationError("Malformed hostname: hostname is empty.")

    ip_literal = parse_ip_literal(stripped)
    if ip_literal is not None:
        formatted = f"[{ip_literal}]" if isinstance(ip_literal, ipaddress.IPv6Address) else str(ip_literal)
        return formatted, formatted, False

    if len(stripped) > 253:
        raise URLValidationError("Malformed hostname: exceeds 253 characters.")

    try:
        ascii_bytes = idna.encode(stripped, uts46=True)
        ascii_host = ascii_bytes.decode("ascii").lower()
    except idna.IDNAError as exc:
        raise URLValidationError("Malformed internationalized hostname.") from exc

    labels = ascii_host.split(".")
    if len(labels) < 2 and ascii_host != "localhost":
        raise URLValidationError("Malformed hostname: domain must include a top-level label.")
    for label in labels:
        if not label or not _HOSTNAME_LABEL_RE.match(label):
            raise URLValidationError("Malformed hostname label detected.")

    try:
        unicode_host = idna.decode(ascii_host)
    except idna.IDNAError:
        unicode_host = ascii_host

    is_punycode = any(label.startswith("xn--") for label in labels)
    return ascii_host, unicode_host, is_punycode


def validate_and_normalize_url(raw_input: str) -> ValidatedURL:
    """Validate and normalize an HTTP/HTTPS URL safely without silently altering target intent."""
    if not isinstance(raw_input, str):
        raise URLValidationError("URL input must be a string.")

    trimmed = raw_input.strip()
    if not trimmed:
        raise URLValidationError("URL cannot be empty.")

    if len(trimmed) > MAX_URL_LENGTH:
        raise URLValidationError(f"URL exceeds maximum allowed length of {MAX_URL_LENGTH} characters.")

    if _CONTROL_OR_SPACE_RE.search(trimmed):
        raise URLValidationError("Malformed URL: whitespace or control characters are not permitted.")

    try:
        parts = urlsplit(trimmed)
    except ValueError as exc:
        raise URLValidationError("Malformed URL syntax.") from exc

    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise URLValidationError(
            f"Unsupported URL scheme '{scheme or 'missing'}'. Only HTTP and HTTPS are permitted."
        )

    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise URLValidationError("URLs containing embedded credentials (user:pass@) are rejected.")

    if not parts.hostname:
        raise URLValidationError("Malformed URL: missing hostname.")

    try:
        explicit_port = parts.port
    except ValueError as exc:
        raise URLValidationError("Malformed port number in URL.") from exc

    if explicit_port is not None and not (1 <= explicit_port <= 65535):
        raise URLValidationError("Port number out of valid 1-65535 range.")

    ascii_host, unicode_host, is_punycode = _decode_idna_pair(parts.hostname)
    ip_obj = parse_ip_literal(ascii_host)
    is_ip = ip_obj is not None
    ip_ver = ip_obj.version if ip_obj is not None else None

    # Strip default port only during canonical normalization
    default_port = 80 if scheme == "http" else 443
    effective_port = None if explicit_port == default_port else explicit_port
    host_netloc = f"[{ip_obj}]" if (ip_obj is not None and ip_obj.version == 6) else ascii_host
    normalized_netloc = f"{host_netloc}:{effective_port}" if effective_port else host_netloc

    normalized_path = parts.path if parts.path else "/"
    normalized_target = urlunsplit((scheme, normalized_netloc, normalized_path, parts.query, ""))

    redacted_submitted: RedactedURLResult = redact_url(trimmed)
    redacted_normalized: RedactedURLResult = redact_url(normalized_target)

    query_names = [k for k, _ in parse_qsl(parts.query, keep_blank_values=True)]
    labels = ascii_host.split(".")
    subdomain_count = max(0, len(labels) - 2) if not is_ip else 0
    unusual_port = effective_port is not None and effective_port not in (80, 443)
    suspicious_encoding = bool(
        re.search(r"%00|%2f|%5c|%40|%[0-9a-f]{2}.*%[0-9a-f]{2}", trimmed, re.IGNORECASE)
    )

    notes: list[str] = []
    if is_ip:
        notes.append(f"Host is an IPv{ip_ver} literal.")
    if is_punycode:
        notes.append(f"Internationalized domain (IDN): {unicode_host} ({ascii_host}).")
    if unusual_port:
        notes.append(f"Non-standard port :{effective_port} specified.")
    if suspicious_encoding:
        notes.append("Multiple or sensitive percent-encoded sequences present in URL.")

    return ValidatedURL(
        ephemeral_target_url=normalized_target,
        redacted_submitted_url=redacted_submitted.redacted_url,
        redacted_normalized_url=redacted_normalized.redacted_url,
        url_sha256=redacted_normalized.url_sha256,
        sensitive_params_redacted=sorted(
            set(redacted_submitted.sensitive_params_redacted + redacted_normalized.sensitive_params_redacted)
        ),
        scheme=scheme,
        ascii_hostname=ascii_host,
        unicode_hostname=unicode_host,
        port=effective_port,
        path=normalized_path,
        query_param_names=query_names,
        fragment_present=bool(parts.fragment),
        is_ip_literal=is_ip,
        ip_version=ip_ver,
        is_punycode=is_punycode,
        subdomain_count=subdomain_count,
        unusual_port=unusual_port,
        suspicious_encoding=suspicious_encoding,
        structural_notes=notes,
    )
