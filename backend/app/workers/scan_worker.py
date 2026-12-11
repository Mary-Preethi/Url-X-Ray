"""Durable PostgreSQL-backed (and SQLite WAL dev-compatible) investigation worker."""

from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import AsyncSessionLocal, init_db_schema
from app.models.scan import Scan, ScanJob
from app.services.orchestrator import run_scan_pipeline

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("urlxray.worker")


def build_worker_id() -> str:
    return f"{socket.gethostname()}-{os.getpid()}"


async def claim_next_job(session: AsyncSession, worker_id: str) -> ScanJob | None:
    """Atomically claim the next pending or expired-lease job."""
    now = datetime.now(timezone.utc)
    lease_expires = now + timedelta(seconds=settings.worker_lease_seconds)
    dialect = session.bind.dialect.name if session.bind is not None else ""

    claim_filter = and_(
        ScanJob.attempts < ScanJob.max_attempts,
        or_(
            and_(ScanJob.status == "PENDING", ScanJob.next_run_at <= now),
            and_(ScanJob.status == "CLAIMED", ScanJob.lease_expires_at <= now),
        ),
    )

    if dialect == "postgresql":
        stmt = (
            select(ScanJob)
            .where(claim_filter)
            .order_by(ScanJob.next_run_at.asc(), ScanJob.created_at.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        result = await session.execute(stmt)
        job = result.scalar_one_or_none()
        if job is None:
            return None

        job.status = "CLAIMED"
        job.attempts += 1
        job.locked_by = worker_id
        job.locked_at = now
        job.lease_expires_at = lease_expires
        await session.commit()
        return job

    # SQLite fallback: atomic conditional UPDATE on candidate row ID
    candidate_stmt = (
        select(ScanJob.id, ScanJob.status, ScanJob.attempts)
        .where(claim_filter)
        .order_by(ScanJob.next_run_at.asc(), ScanJob.created_at.asc())
        .limit(1)
    )
    row = (await session.execute(candidate_stmt)).first()
    if row is None:
        return None

    job_id, prev_status, prev_attempts = row
    upd = (
        update(ScanJob)
        .where(
            and_(
                ScanJob.id == job_id,
                ScanJob.status == prev_status,
                ScanJob.attempts == prev_attempts,
            )
        )
        .values(
            status="CLAIMED",
            attempts=prev_attempts + 1,
            locked_by=worker_id,
            locked_at=now,
            lease_expires_at=lease_expires,
            updated_at=now,
        )
    )
    res = await session.execute(upd)
    if res.rowcount != 1:
        await session.rollback()
        return None

    await session.commit()
    return await session.get(ScanJob, job_id)


async def process_one_job(
    session: AsyncSession,
    worker_id: str,
    *,
    allow_test_loopback: bool = False,
) -> bool:
    """Claim and process a single job; return True if a job was handled."""
    job = await claim_next_job(session, worker_id)
    if job is None:
        return False

    scan = await session.get(Scan, job.scan_id)
    if scan is None:
        job.status = "FAILED"
        job.ephemeral_target_url = None
        job.last_error = "Parent scan record missing."
        await session.commit()
        return True

    try:
        await run_scan_pipeline(
            session,
            scan,
            job,
            allow_test_loopback=allow_test_loopback,
        )
    except Exception as exc:
        logger.error("Worker execution failed for scan %s (%s)", scan.id, type(exc).__name__)
        now = datetime.now(timezone.utc)
        job.last_error = f"Worker error: {type(exc).__name__}"
        job.locked_by = None
        job.lease_expires_at = None

        if job.attempts >= job.max_attempts:
            job.status = "DEAD_LETTER"
            job.ephemeral_target_url = None
            scan.status = "FAILED"
            scan.error_summary = "Investigation failed after maximum retry attempts."
            scan.completed_at = now
        else:
            backoff_seconds = 2 ** job.attempts
            job.status = "PENDING"
            job.next_run_at = now + timedelta(seconds=backoff_seconds)
            scan.status = "QUEUED"
        await session.commit()

    return True


async def run_worker_loop(stop_event: asyncio.Event) -> None:
    await init_db_schema()
    worker_id = build_worker_id()
    logger.info("Durable scan worker active: %s", worker_id)
    while not stop_event.is_set():
        handled = False
        try:
            async with AsyncSessionLocal() as session:
                handled = await process_one_job(session, worker_id)
        except Exception as exc:  # pragma: no cover - runtime resilience guard
            logger.warning("Worker poll cycle error (%s)", type(exc).__name__)

        if handled:
            continue

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.worker_poll_interval_seconds)
        except asyncio.TimeoutError:
            continue


def main() -> None:
    stop_event = asyncio.Event()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    try:
        loop.run_until_complete(run_worker_loop(stop_event))
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        loop.close()


if __name__ == "__main__":
    main()
