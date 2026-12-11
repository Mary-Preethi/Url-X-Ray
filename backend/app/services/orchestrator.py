from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scan import RedirectHop, Scan, ScanJob
from app.services.redirect_engine.inspector import investigate_redirects

logger = logging.getLogger("urlxray.orchestrator")

STAGE_DEFINITIONS = [
    (1, "URL validation"),
    (2, "Redirect investigation"),
    (3, "Domain intelligence retrieval"),
    (4, "DNS and TLS inspection"),
    (5, "Threat reputation lookup"),
    (6, "URL pattern analysis"),
    (7, "Risk assessment"),
    (8, "Explanation generation"),
]


def build_initial_stages(stage1_detail: str = "Validated & redacted") -> dict[str, Any]:
    stages: list[dict[str, Any]] = []
    for num, name in STAGE_DEFINITIONS:
        if num == 1:
            stages.append(
                {
                    "stage_number": num,
                    "name": name,
                    "status": "COMPLETED",
                    "detail": stage1_detail,
                }
            )
        else:
            stages.append(
                {
                    "stage_number": num,
                    "name": name,
                    "status": "PENDING",
                    "detail": None,
                }
            )
    return {"stages": stages}


def _update_stage(
    stages_payload: dict[str, Any],
    stage_num: int,
    status: str,
    detail: str | None = None,
) -> dict[str, Any]:
    updated = []
    for entry in stages_payload.get("stages", []):
        item = dict(entry)
        if item.get("stage_number") == stage_num:
            item["status"] = status
            item["detail"] = detail
        updated.append(item)
    return {"stages": updated}


async def run_scan_pipeline(
    session: AsyncSession,
    scan: Scan,
    job: ScanJob,
    *,
    allow_test_loopback: bool = False,
) -> None:
    """Execute the investigation pipeline durably, updating PostgreSQL/DB after each stage."""
    started = time.monotonic()
    target_url = job.ephemeral_target_url
    if not target_url:
        scan.status = "FAILED"
        scan.error_summary = "Investigation target unavailable in job state."
        scan.completed_at = datetime.now(timezone.utc)
        await session.commit()
        return

    stages_state = dict(scan.stages_state or build_initial_stages())
    stages_state = _update_stage(stages_state, 2, "IN_PROGRESS", "Tracing server-side HTTP hops...")
    scan.status = "RUNNING"
    scan.current_stage = 2
    scan.stages_state = stages_state
    await session.commit()

    # Replace any stale hops from an interrupted previous attempt
    await session.execute(delete(RedirectHop).where(RedirectHop.scan_id == scan.id))
    await session.commit()

    redirect_res = await investigate_redirects(
        target_url,
        allow_test_loopback=allow_test_loopback,
    )

    for hop in redirect_res.hops:
        session.add(
            RedirectHop(
                scan_id=scan.id,
                hop_number=hop.hop_number,
                url=hop.url_redacted,
                hostname=hop.hostname,
                http_status=hop.http_status,
                location_header=hop.location_header_redacted,
                redirect_type=hop.redirect_type,
                resolution_status=hop.resolution_status,
                resolved_ip=hop.resolved_ip,
                ip_version=hop.ip_version,
                latency_ms=hop.latency_ms,
                timestamp=hop.timestamp,
                error_detail=hop.error_detail,
            )
        )

    stage2_status = "COMPLETED" if redirect_res.outcome == "RESOLVED" else "FAILED"
    stages_state = _update_stage(
        stages_state,
        2,
        stage2_status,
        redirect_res.summary_message,
    )

    # Phases 3-5 modules will execute Stages 3-8; mark honestly as SKIPPED in Phase 2
    phase_notes = {
        3: "RDAP retrieval scheduled for Phase 3",
        4: "Full DNS & TLS inspection scheduled for Phase 3",
        5: "Threat reputation lookup scheduled for Phase 4",
        6: "URL pattern analysis scheduled for Phase 5",
        7: "Deterministic risk scoring scheduled for Phase 5",
        8: "Explanation synthesis scheduled for Phase 5",
    }
    for stage_num, note in phase_notes.items():
        stages_state = _update_stage(stages_state, stage_num, "SKIPPED", note)

    scan.final_destination = redirect_res.final_destination_redacted
    scan.stages_state = stages_state
    scan.current_stage = 2
    scan.limitations = [
        redirect_res.server_side_only_notice,
        "Domain intelligence (RDAP/DNS/TLS), threat intelligence, and risk scoring are scheduled for Phases 3-5.",
    ]

    if redirect_res.outcome == "RESOLVED":
        scan.status = "PARTIALLY_COMPLETED"
        scan.error_summary = None
    elif redirect_res.outcome == "PARTIAL":
        scan.status = "PARTIALLY_COMPLETED"
        scan.error_summary = redirect_res.summary_message
    else:
        scan.status = "FAILED"
        scan.error_summary = redirect_res.summary_message

    scan.completed_at = datetime.now(timezone.utc)
    scan.duration_ms = max(1, int((time.monotonic() - started) * 1000))

    # Scrub ephemeral target immediately upon finishing
    job.ephemeral_target_url = None
    job.status = "COMPLETED"
    job.locked_by = None
    job.lease_expires_at = None

    await session.commit()
    logger.info(
        "Scan %s finished with status=%s hops=%d",
        scan.id,
        scan.status,
        len(redirect_res.hops),
    )
