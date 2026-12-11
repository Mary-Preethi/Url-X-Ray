from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ScanStatus = Literal[
    "QUEUED",
    "VALIDATING",
    "RUNNING",
    "PARTIALLY_COMPLETED",
    "COMPLETED",
    "FAILED",
]

RiskClassification = Literal[
    "LOW_OBSERVED_RISK",
    "SUSPICIOUS",
    "HIGH_RISK",
    "INSUFFICIENT_DATA",
]

IntegrationStatus = Literal[
    "FOUND",
    "NO_MATCH_FOUND",
    "UNAVAILABLE",
    "FAILED",
    "UNSUPPORTED",
    "NOT_PERFORMED",
]

StageStatus = Literal["PENDING", "IN_PROGRESS", "COMPLETED", "FAILED", "SKIPPED"]


class HealthResponse(BaseModel):
    status: str
    service: str
    scanner_enabled: bool
    integrations: dict[str, bool]


class CreateScanRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)


class ScanStageState(BaseModel):
    stage_number: int
    name: str
    status: StageStatus
    detail: str | None = None


class ScanSummaryResponse(BaseModel):
    id: str
    submitted_url: str
    normalized_url: str
    final_destination: str | None = None
    sensitive_params_redacted: list[str] = Field(default_factory=list)
    status: ScanStatus
    current_stage: int
    stages: list[ScanStageState] = Field(default_factory=list)
    risk_classification: RiskClassification | None = None
    risk_score: int | None = None
    confidence: Literal["HIGH", "MEDIUM", "LOW"] | None = None
    limitations: list[str] = Field(default_factory=list)
    error_summary: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    duration_ms: int | None = None


class ScanListResponse(BaseModel):
    items: list[ScanSummaryResponse]
    total: int


class RedirectHopResponse(BaseModel):
    hop_number: int
    url: str
    hostname: str
    http_status: int | None = None
    location_header: str | None = None
    redirect_type: str | None = None
    resolution_status: str
    resolved_ip: str | None = None
    ip_version: int | None = None
    latency_ms: int | None = None
    timestamp: datetime
    error_detail: str | None = None


class RedirectChainResponse(BaseModel):
    scan_id: str
    total_hops: int
    redirect_count: int
    final_destination: str | None = None
    summary_message: str
    server_side_only_notice: str
    hops: list[RedirectHopResponse]
