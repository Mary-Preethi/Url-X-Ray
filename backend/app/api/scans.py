from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.session import get_db
from app.models.scan import RedirectHop, Scan, ScanJob
from app.schemas.scan import (
    CreateScanRequest,
    RedirectChainResponse,
    RedirectHopResponse,
    ScanListResponse,
    ScanStageState,
    ScanSummaryResponse,
)
from app.security.ip_guard import SSRFBlockedError, parse_ip_literal, validate_outbound_ip
from app.security.rate_limiter import SlidingWindowRateLimiter
from app.security.url_redactor import redact_url_string
from app.services.orchestrator import build_initial_stages
from app.services.redirect_engine.inspector import REDIRECT_STATUS_NAMES
from app.services.url_validation.validator import URLValidationError, validate_and_normalize_url

router = APIRouter(prefix="/api/scans", tags=["scans"])
settings = get_settings()
scan_rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.rate_limit_requests_per_minute,
    window_seconds=60,
)


def _scan_to_summary(scan: Scan) -> ScanSummaryResponse:
    raw_stages = (scan.stages_state or {}).get("stages", [])
    stages = [ScanStageState(**item) for item in raw_stages]
    return ScanSummaryResponse(
        id=scan.id,
        submitted_url=redact_url_string(scan.submitted_url),
        normalized_url=redact_url_string(scan.normalized_url),
        final_destination=redact_url_string(scan.final_destination) if scan.final_destination else None,
        sensitive_params_redacted=scan.sensitive_params_redacted or [],
        status=scan.status,  # type: ignore[arg-type]
        current_stage=scan.current_stage,
        stages=stages,
        risk_classification=scan.risk_classification,  # type: ignore[arg-type]
        risk_score=scan.risk_score,
        confidence=scan.confidence,  # type: ignore[arg-type]
        limitations=scan.limitations or [],
        error_summary=scan.error_summary,
        created_at=scan.created_at,
        completed_at=scan.completed_at,
        duration_ms=scan.duration_ms,
    )


@router.post("", response_model=ScanSummaryResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(
    payload: CreateScanRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ScanSummaryResponse:
    if not settings.scanner_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Public URL scanning is currently disabled by server policy.",
        )

    client_ip = request.client.host if request.client else "unknown"
    allowed, retry_after = scan_rate_limiter.check_and_consume(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before submitting another URL.",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        validated = validate_and_normalize_url(payload.url)
    except URLValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Immediate SSRF rejection for obvious literal private/loopback/internal targets
    lower_host = validated.ascii_hostname.lower()
    if (
        lower_host == "localhost"
        or lower_host.endswith(".localhost")
        or lower_host.endswith(".local")
        or lower_host.endswith(".internal")
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Target hostname is prohibited by SSRF policy.",
        )

    ip_literal = parse_ip_literal(validated.ascii_hostname)
    if ip_literal is not None:
        try:
            validate_outbound_ip(str(ip_literal))
        except SSRFBlockedError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

    # Coalesce duplicate active scans within a 30-second window
    recent_cutoff = datetime.now(timezone.utc) - timedelta(seconds=30)
    existing_stmt = (
        select(Scan)
        .where(
            and_(
                Scan.url_sha256 == validated.url_sha256,
                Scan.status.in_(["QUEUED", "VALIDATING", "RUNNING"]),
                Scan.created_at >= recent_cutoff,
            )
        )
        .order_by(desc(Scan.created_at))
        .limit(1)
    )
    existing = (await db.execute(existing_stmt)).scalar_one_or_none()
    if existing is not None:
        return _scan_to_summary(existing)

    stage1_note = (
        f"Validated & masked sensitive params: {', '.join(validated.sensitive_params_redacted)}"
        if validated.sensitive_params_redacted
        else "HTTP/HTTPS syntax & normalization verified"
    )

    scan = Scan(
        url_sha256=validated.url_sha256,
        submitted_url=validated.redacted_submitted_url,
        normalized_url=validated.redacted_normalized_url,
        sensitive_params_redacted=validated.sensitive_params_redacted,
        status="QUEUED",
        current_stage=1,
        stages_state=build_initial_stages(stage1_note),
        limitations=[],
    )
    db.add(scan)
    await db.flush()

    job = ScanJob(
        scan_id=scan.id,
        status="PENDING",
        attempts=0,
        max_attempts=settings.worker_max_attempts,
        ephemeral_target_url=validated.ephemeral_target_url,
    )
    db.add(job)
    await db.commit()
    await db.refresh(scan)

    return _scan_to_summary(scan)


@router.get("", response_model=ScanListResponse)
async def list_scans(
    limit: int = Query(default=15, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> ScanListResponse:
    total = (await db.execute(select(func.count()).select_from(Scan))).scalar_one()
    rows = (
        await db.execute(
            select(Scan).order_by(desc(Scan.created_at)).offset(offset).limit(limit)
        )
    ).scalars().all()
    return ScanListResponse(items=[_scan_to_summary(s) for s in rows], total=total)


@router.get("/{scan_id}", response_model=ScanSummaryResponse)
async def get_scan(scan_id: str, db: AsyncSession = Depends(get_db)) -> ScanSummaryResponse:
    scan = await db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return _scan_to_summary(scan)


@router.get("/{scan_id}/redirects", response_model=RedirectChainResponse)
async def get_scan_redirects(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
) -> RedirectChainResponse:
    scan = await db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")

    hops = (
        await db.execute(
            select(RedirectHop)
            .where(RedirectHop.scan_id == scan_id)
            .order_by(RedirectHop.hop_number.asc())
        )
    ).scalars().all()

    redirect_count = sum(1 for h in hops if h.http_status in REDIRECT_STATUS_NAMES)
    if not hops:
        summary = "Redirect investigation pending or did not produce hops."
    elif redirect_count == 0 and hops[-1].resolution_status == "FINAL_DESTINATION":
        summary = "No HTTP redirect detected. The original URL resolved directly."
    elif hops[-1].resolution_status == "FINAL_DESTINATION":
        summary = f"Resolved after {redirect_count} HTTP redirect hop(s)."
    else:
        summary = scan.error_summary or "Redirect chain ended before final resolution."

    return RedirectChainResponse(
        scan_id=scan.id,
        total_hops=len(hops),
        redirect_count=redirect_count,
        final_destination=redact_url_string(scan.final_destination) if scan.final_destination else None,
        summary_message=summary,
        server_side_only_notice=(
            "Only server-side HTTP redirects were inspected. JavaScript, meta-refresh tags, "
            "and browser-rendered navigation are not executed."
        ),
        hops=[
            RedirectHopResponse(
                hop_number=h.hop_number,
                url=redact_url_string(h.url),
                hostname=h.hostname,
                http_status=h.http_status,
                location_header=redact_url_string(h.location_header) if h.location_header else None,
                redirect_type=h.redirect_type,
                resolution_status=h.resolution_status,
                resolved_ip=h.resolved_ip,
                ip_version=h.ip_version,
                latency_ms=h.latency_ms,
                timestamp=h.timestamp,
                error_detail=h.error_detail,
            )
            for h in hops
        ],
    )


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scan(scan_id: str, db: AsyncSession = Depends(get_db)) -> Response:
    scan = await db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    await db.delete(scan)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
