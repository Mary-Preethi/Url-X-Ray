from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    url_sha256: Mapped[str] = mapped_column(String(64), index=True)
    submitted_url: Mapped[str] = mapped_column(Text)
    normalized_url: Mapped[str] = mapped_column(Text)
    final_destination: Mapped[str | None] = mapped_column(Text, nullable=True)
    sensitive_params_redacted: Mapped[list[str]] = mapped_column(JSON, default=list)

    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)
    current_stage: Mapped[int] = mapped_column(Integer, default=1)
    stages_state: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    risk_classification: Mapped[str | None] = mapped_column(String(32), nullable=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[str | None] = mapped_column(String(16), nullable=True)
    limitations: Mapped[list[str]] = mapped_column(JSON, default=list)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    job: Mapped[ScanJob | None] = relationship(back_populates="scan", uselist=False, cascade="all, delete-orphan")
    redirect_hops: Mapped[list[RedirectHop]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    domain_intelligence: Mapped[DomainIntelligence | None] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )
    threat_findings: Mapped[list[ThreatFinding]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    security_indicators: Mapped[list[SecurityIndicator]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    ai_explanation: Mapped[AIExplanation | None] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )


class ScanJob(Base):
    """Durable PostgreSQL-backed background job record with lease and retry support."""

    __tablename__ = "scan_jobs"
    __table_args__ = (
        Index("ix_scan_jobs_claimable", "status", "next_run_at", "lease_expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="PENDING", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    locked_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # Ephemeral target URL for worker execution; scrubbed immediately on completion or failure.
    ephemeral_target_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    scan: Mapped[Scan] = relationship(back_populates="job")


class RedirectHop(Base):
    __tablename__ = "redirect_hops"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    hop_number: Mapped[int] = mapped_column(Integer)
    url: Mapped[str] = mapped_column(Text)
    hostname: Mapped[str] = mapped_column(String(255))
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    location_header: Mapped[str | None] = mapped_column(Text, nullable=True)
    redirect_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(32))
    resolved_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    scan: Mapped[Scan] = relationship(back_populates="redirect_hops")


class DomainIntelligence(Base):
    __tablename__ = "domain_intelligence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), unique=True, index=True)
    domain: Mapped[str] = mapped_column(String(255))
    registrar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    registration_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    domain_age_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    domain_status: Mapped[list[str]] = mapped_column(JSON, default=list)
    nameservers: Mapped[list[str]] = mapped_column(JSON, default=list)
    dns_records: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    tls_info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    rdap_status: Mapped[str] = mapped_column(String(32), default="NOT_PERFORMED")
    dns_status: Mapped[str] = mapped_column(String(32), default="NOT_PERFORMED")
    tls_status: Mapped[str] = mapped_column(String(32), default="NOT_PERFORMED")
    lookup_notes: Mapped[list[str]] = mapped_column(JSON, default=list)

    scan: Mapped[Scan] = relationship(back_populates="domain_intelligence")


class ThreatFinding(Base):
    __tablename__ = "threat_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(128))
    lookup_status: Mapped[str] = mapped_column(String(32))
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    severity: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    scan: Mapped[Scan] = relationship(back_populates="threat_findings")


class SecurityIndicator(Base):
    __tablename__ = "security_indicators"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    indicator_code: Mapped[str] = mapped_column(String(64))
    indicator_name: Mapped[str] = mapped_column(String(255))
    severity: Mapped[str] = mapped_column(String(32))
    evidence: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    why_it_matters: Mapped[str] = mapped_column(Text)

    scan: Mapped[Scan] = relationship(back_populates="security_indicators")


class AIExplanation(Base):
    __tablename__ = "ai_explanations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), unique=True, index=True)
    generation_status: Mapped[str] = mapped_column(String(32))
    executive_summary: Mapped[str] = mapped_column(Text)
    why_suspicious: Mapped[str] = mapped_column(Text)
    what_was_detected: Mapped[list[str]] = mapped_column(JSON, default=list)
    what_was_not_detected: Mapped[list[str]] = mapped_column(JSON, default=list)
    missing_information: Mapped[list[str]] = mapped_column(JSON, default=list)
    potential_impact: Mapped[str] = mapped_column(Text)
    recommended_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    beginner_notes: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)

    scan: Mapped[Scan] = relationship(back_populates="ai_explanation")
