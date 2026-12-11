from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import dns.asyncresolver
import httpx

from app.core.config import get_settings
from app.security.ip_guard import (
    HostResolutionError,
    SSRFBlockedError,
    resolve_and_validate_outbound_ips,
)
from app.security.pinned_transport import PinnedAsyncHTTPTransport
from app.security.url_redactor import redact_url_string
from app.services.url_validation.validator import (
    URLValidationError,
    validate_and_normalize_url,
)

REDIRECT_STATUS_NAMES = {
    301: "301 Moved Permanently",
    302: "302 Found",
    303: "303 See Other",
    307: "307 Temporary Redirect",
    308: "308 Permanent Redirect",
}

RESTRICTED_DOWNLOAD_PREFIXES = (
    "application/x-msdownload",
    "application/x-dosexec",
    "application/x-executable",
    "application/vnd.microsoft.portable-executable",
    "application/octet-stream",
    "application/zip",
    "application/x-msi",
)


class ShortenerRegistry:
    """Loads recognized URL shortener domains from external JSON configuration."""

    def __init__(self, config_path: Path | None = None) -> None:
        settings = get_settings()
        self.config_path = config_path or (settings.config_dir / "shorteners.json")
        self._domains: frozenset[str] = self._load()

    def _load(self) -> frozenset[str]:
        if not self.config_path.exists():
            return frozenset()
        data = json.loads(self.config_path.read_text(encoding="utf-8"))
        return frozenset(d.strip().lower() for d in data.get("domains", []) if isinstance(d, str))

    def is_shortener(self, hostname: str) -> bool:
        host = hostname.strip().lower().rstrip(".")
        return host in self._domains or any(host.endswith(f".{d}") for d in self._domains)


@dataclass
class RedirectHopRecord:
    hop_number: int
    url_redacted: str
    hostname: str
    http_status: int | None
    location_header_redacted: str | None
    redirect_type: str | None
    resolution_status: str
    resolved_ip: str | None
    ip_version: int | None
    latency_ms: int
    timestamp: datetime
    error_detail: str | None = None
    is_shortener: bool = False


@dataclass
class RedirectInvestigationResult:
    hops: list[RedirectHopRecord] = field(default_factory=list)
    final_destination_redacted: str | None = None
    final_hostname: str | None = None
    final_pinned_ip: str | None = None
    final_ip_version: int | None = None
    redirect_count: int = 0
    shortener_detected: bool = False
    shortener_domains: list[str] = field(default_factory=list)
    outcome: str = "RESOLVED"  # RESOLVED | PARTIAL | FAILED | BLOCKED
    summary_message: str = ""
    server_side_only_notice: str = (
        "Only server-side HTTP redirects were inspected. JavaScript, meta-refresh tags, "
        "and browser-rendered navigation are not executed."
    )


async def investigate_redirects(
    initial_target_url: str,
    *,
    max_redirects: int | None = None,
    connect_timeout: float | None = None,
    read_timeout: float | None = None,
    total_timeout: float | None = None,
    max_response_bytes: int | None = None,
    resolver: dns.asyncresolver.Resolver | None = None,
    shortener_registry: ShortenerRegistry | None = None,
    allow_test_loopback: bool = False,
) -> RedirectInvestigationResult:
    """Safely trace HTTP redirects hop by hop using pinned-IP transport."""
    settings = get_settings()
    max_hops = max_redirects if max_redirects is not None else settings.scan_max_redirects
    conn_to = connect_timeout if connect_timeout is not None else settings.scan_connect_timeout_seconds
    read_to = read_timeout if read_timeout is not None else settings.scan_read_timeout_seconds
    total_to = total_timeout if total_timeout is not None else settings.scan_total_timeout_seconds
    max_bytes = max_response_bytes if max_response_bytes is not None else settings.scan_max_response_bytes
    shorteners = shortener_registry or ShortenerRegistry()

    started_at = time.monotonic()
    current_target = initial_target_url
    visited_urls: set[str] = set()
    hops: list[RedirectHopRecord] = []
    shortener_domains: list[str] = []

    for hop_idx in range(1, max_hops + 2):
        elapsed = time.monotonic() - started_at
        if elapsed >= total_to:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=redact_url_string(current_target),
                    hostname=_safe_host(current_target),
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="TIMEOUT",
                    resolved_ip=None,
                    ip_version=None,
                    latency_ms=int((time.monotonic() - started_at) * 1000),
                    timestamp=datetime.now(timezone.utc),
                    error_detail="Total investigation timeout budget exceeded.",
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL" if len(hops) > 1 else "FAILED",
                summary_message="Redirect investigation exceeded total timeout budget.",
            )

        try:
            validated = validate_and_normalize_url(current_target)
        except URLValidationError as exc:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=redact_url_string(current_target),
                    hostname=_safe_host(current_target),
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="INVALID_TARGET",
                    resolved_ip=None,
                    ip_version=None,
                    latency_ms=0,
                    timestamp=datetime.now(timezone.utc),
                    error_detail=str(exc),
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL" if len(hops) > 1 else "FAILED",
                summary_message=f"Redirect hop rejected: {exc}",
            )

        if validated.ephemeral_target_url in visited_urls:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="REDIRECT_LOOP",
                    resolved_ip=None,
                    ip_version=None,
                    latency_ms=0,
                    timestamp=datetime.now(timezone.utc),
                    error_detail="Redirect loop detected (destination already visited in chain).",
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL",
                summary_message="Redirect loop detected before reaching a final destination.",
            )
        visited_urls.add(validated.ephemeral_target_url)

        is_shortener = shorteners.is_shortener(validated.ascii_hostname)
        if is_shortener and validated.ascii_hostname not in shortener_domains:
            shortener_domains.append(validated.ascii_hostname)

        hop_start = time.monotonic()
        try:
            candidates = await resolve_and_validate_outbound_ips(
                validated.ascii_hostname,
                resolver=resolver,
                allow_test_loopback=allow_test_loopback,
            )
        except SSRFBlockedError as exc:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="BLOCKED_SSRF",
                    resolved_ip=None,
                    ip_version=None,
                    latency_ms=int((time.monotonic() - hop_start) * 1000),
                    timestamp=datetime.now(timezone.utc),
                    error_detail=str(exc),
                    is_shortener=is_shortener,
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="BLOCKED",
                summary_message="Prohibited destination blocked by SSRF IP policy.",
            )
        except HostResolutionError as exc:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="DNS_FAILED",
                    resolved_ip=None,
                    ip_version=None,
                    latency_ms=int((time.monotonic() - hop_start) * 1000),
                    timestamp=datetime.now(timezone.utc),
                    error_detail=str(exc),
                    is_shortener=is_shortener,
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL" if len(hops) > 1 else "FAILED",
                summary_message=f"DNS resolution failed for {validated.ascii_hostname}.",
            )

        pinned = candidates[0]
        transport = PinnedAsyncHTTPTransport(
            pinned_ip=pinned.address,
            verify=True,
            allow_test_loopback=allow_test_loopback,
        )

        timeout_cfg = httpx.Timeout(connect=conn_to, read=read_to, write=conn_to, pool=conn_to)
        headers = {
            "User-Agent": "URL-X-RAY/0.2 (+controlled-server-inspection)",
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
            "Accept-Encoding": "identity",
            "Connection": "close",
        }

        try:
            async with httpx.AsyncClient(
                transport=transport,
                follow_redirects=False,
                timeout=timeout_cfg,
            ) as client:
                async with client.stream("GET", validated.ephemeral_target_url, headers=headers) as resp:
                    status_code = resp.status_code
                    content_type = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
                    raw_location = resp.headers.get("location")
                    content_len_hdr = resp.headers.get("content-length")

                    if content_len_hdr and content_len_hdr.isdigit() and int(content_len_hdr) > max_bytes:
                        # We still capture status & redirect headers safely without downloading body
                        if status_code not in REDIRECT_STATUS_NAMES:
                            hops.append(
                                RedirectHopRecord(
                                    hop_number=hop_idx,
                                    url_redacted=validated.redacted_normalized_url,
                                    hostname=validated.ascii_hostname,
                                    http_status=status_code,
                                    location_header_redacted=None,
                                    redirect_type=None,
                                    resolution_status="OVERSIZED_RESPONSE",
                                    resolved_ip=pinned.address,
                                    ip_version=pinned.version,
                                    latency_ms=int((time.monotonic() - hop_start) * 1000),
                                    timestamp=datetime.now(timezone.utc),
                                    error_detail=f"Response body exceeds {max_bytes}-byte inspection ceiling; body skipped.",
                                    is_shortener=is_shortener,
                                )
                            )
                            return RedirectInvestigationResult(
                                hops=hops,
                                final_destination_redacted=validated.redacted_normalized_url,
                                final_hostname=validated.ascii_hostname,
                                final_pinned_ip=pinned.address,
                                final_ip_version=pinned.version,
                                redirect_count=max(0, len(hops) - 1),
                                shortener_detected=bool(shortener_domains),
                                shortener_domains=shortener_domains,
                                outcome="PARTIAL",
                                summary_message="Destination returned an oversized response; headers inspected without downloading body.",
                            )

                    if any(content_type.startswith(prefix) for prefix in RESTRICTED_DOWNLOAD_PREFIXES):
                        hops.append(
                            RedirectHopRecord(
                                hop_number=hop_idx,
                                url_redacted=validated.redacted_normalized_url,
                                hostname=validated.ascii_hostname,
                                http_status=status_code,
                                location_header_redacted=None,
                                redirect_type=None,
                                resolution_status="RESTRICTED_CONTENT_TYPE",
                                resolved_ip=pinned.address,
                                ip_version=pinned.version,
                                latency_ms=int((time.monotonic() - hop_start) * 1000),
                                timestamp=datetime.now(timezone.utc),
                                error_detail=f"Binary or executable content-type ({content_type}) was not downloaded.",
                                is_shortener=is_shortener,
                            )
                        )
                        return RedirectInvestigationResult(
                            hops=hops,
                            final_destination_redacted=validated.redacted_normalized_url,
                            final_hostname=validated.ascii_hostname,
                            final_pinned_ip=pinned.address,
                            final_ip_version=pinned.version,
                            redirect_count=max(0, len(hops) - 1),
                            shortener_detected=bool(shortener_domains),
                            shortener_domains=shortener_domains,
                            outcome="RESOLVED",
                            summary_message="Destination served a restricted binary content-type; headers inspected safely without download.",
                        )

                    # Read bounded sample only to enforce max_bytes against chunked streams
                    if status_code not in REDIRECT_STATUS_NAMES:
                        read_total = 0
                        async for chunk in resp.aiter_bytes(chunk_size=8192):
                            read_total += len(chunk)
                            if read_total > max_bytes:
                                hops.append(
                                    RedirectHopRecord(
                                        hop_number=hop_idx,
                                        url_redacted=validated.redacted_normalized_url,
                                        hostname=validated.ascii_hostname,
                                        http_status=status_code,
                                        location_header_redacted=None,
                                        redirect_type=None,
                                        resolution_status="OVERSIZED_RESPONSE",
                                        resolved_ip=pinned.address,
                                        ip_version=pinned.version,
                                        latency_ms=int((time.monotonic() - hop_start) * 1000),
                                        timestamp=datetime.now(timezone.utc),
                                        error_detail=f"Stream exceeded {max_bytes}-byte safety cap and was aborted.",
                                        is_shortener=is_shortener,
                                    )
                                )
                                return RedirectInvestigationResult(
                                    hops=hops,
                                    final_destination_redacted=validated.redacted_normalized_url,
                                    final_hostname=validated.ascii_hostname,
                                    final_pinned_ip=pinned.address,
                                    final_ip_version=pinned.version,
                                    redirect_count=max(0, len(hops) - 1),
                                    shortener_detected=bool(shortener_domains),
                                    shortener_domains=shortener_domains,
                                    outcome="PARTIAL",
                                    summary_message="Stream aborted after reaching response-size safety cap.",
                                )
        except httpx.TimeoutException:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="TIMEOUT",
                    resolved_ip=pinned.address,
                    ip_version=pinned.version,
                    latency_ms=int((time.monotonic() - hop_start) * 1000),
                    timestamp=datetime.now(timezone.utc),
                    error_detail="Target server timed out during connection or header read.",
                    is_shortener=is_shortener,
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL" if len(hops) > 1 else "FAILED",
                summary_message=f"Connection to {validated.ascii_hostname} timed out.",
            )
        except httpx.HTTPError as exc:
            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=None,
                    location_header_redacted=None,
                    redirect_type=None,
                    resolution_status="CONNECTION_FAILED",
                    resolved_ip=pinned.address,
                    ip_version=pinned.version,
                    latency_ms=int((time.monotonic() - hop_start) * 1000),
                    timestamp=datetime.now(timezone.utc),
                    error_detail=f"HTTP connection failed ({type(exc).__name__}).",
                    is_shortener=is_shortener,
                )
            )
            return RedirectInvestigationResult(
                hops=hops,
                redirect_count=max(0, len(hops) - 1),
                shortener_detected=bool(shortener_domains),
                shortener_domains=shortener_domains,
                outcome="PARTIAL" if len(hops) > 1 else "FAILED",
                summary_message=f"Failed to connect to {validated.ascii_hostname}.",
            )

        latency_ms = int((time.monotonic() - hop_start) * 1000)

        if status_code in REDIRECT_STATUS_NAMES:
            if not raw_location or not raw_location.strip():
                hops.append(
                    RedirectHopRecord(
                        hop_number=hop_idx,
                        url_redacted=validated.redacted_normalized_url,
                        hostname=validated.ascii_hostname,
                        http_status=status_code,
                        location_header_redacted=None,
                        redirect_type=REDIRECT_STATUS_NAMES[status_code],
                        resolution_status="MALFORMED_LOCATION",
                        resolved_ip=pinned.address,
                        ip_version=pinned.version,
                        latency_ms=latency_ms,
                        timestamp=datetime.now(timezone.utc),
                        error_detail="Server returned a redirect status without a Location header.",
                        is_shortener=is_shortener,
                    )
                )
                return RedirectInvestigationResult(
                    hops=hops,
                    redirect_count=max(0, len(hops) - 1),
                    shortener_detected=bool(shortener_domains),
                    shortener_domains=shortener_domains,
                    outcome="PARTIAL",
                    summary_message="Redirect chain halted: missing Location header.",
                )

            resolved_next = urljoin(validated.ephemeral_target_url, raw_location.strip())
            redacted_loc = redact_url_string(resolved_next)

            hops.append(
                RedirectHopRecord(
                    hop_number=hop_idx,
                    url_redacted=validated.redacted_normalized_url,
                    hostname=validated.ascii_hostname,
                    http_status=status_code,
                    location_header_redacted=redacted_loc,
                    redirect_type=REDIRECT_STATUS_NAMES[status_code],
                    resolution_status="REDIRECTED",
                    resolved_ip=pinned.address,
                    ip_version=pinned.version,
                    latency_ms=latency_ms,
                    timestamp=datetime.now(timezone.utc),
                    is_shortener=is_shortener,
                )
            )

            if hop_idx > max_hops:
                return RedirectInvestigationResult(
                    hops=hops,
                    redirect_count=len(hops),
                    shortener_detected=bool(shortener_domains),
                    shortener_domains=shortener_domains,
                    outcome="PARTIAL",
                    summary_message=f"Redirect limit exceeded ({max_hops} redirects maximum).",
                )

            current_target = resolved_next
            continue

        # Non-redirect terminal HTTP status
        hops.append(
            RedirectHopRecord(
                hop_number=hop_idx,
                url_redacted=validated.redacted_normalized_url,
                hostname=validated.ascii_hostname,
                http_status=status_code,
                location_header_redacted=None,
                redirect_type=None,
                resolution_status="FINAL_DESTINATION",
                resolved_ip=pinned.address,
                ip_version=pinned.version,
                latency_ms=latency_ms,
                timestamp=datetime.now(timezone.utc),
                is_shortener=is_shortener,
            )
        )

        redirect_count = len(hops) - 1
        if redirect_count == 0:
            msg = "No HTTP redirect detected. The original URL resolved directly."
        else:
            msg = f"Resolved after {redirect_count} HTTP redirect hop(s)."

        return RedirectInvestigationResult(
            hops=hops,
            final_destination_redacted=validated.redacted_normalized_url,
            final_hostname=validated.ascii_hostname,
            final_pinned_ip=pinned.address,
            final_ip_version=pinned.version,
            redirect_count=redirect_count,
            shortener_detected=bool(shortener_domains),
            shortener_domains=shortener_domains,
            outcome="RESOLVED",
            summary_message=msg,
        )

    return RedirectInvestigationResult(
        hops=hops,
        redirect_count=max(0, len(hops) - 1),
        shortener_detected=bool(shortener_domains),
        shortener_domains=shortener_domains,
        outcome="PARTIAL",
        summary_message=f"Redirect limit exceeded ({max_hops} redirects maximum).",
    )


def _safe_host(url_str: str) -> str:
    try:
        from urllib.parse import urlsplit

        return (urlsplit(url_str).hostname or "unknown")[:255]
    except ValueError:
        return "unknown"
