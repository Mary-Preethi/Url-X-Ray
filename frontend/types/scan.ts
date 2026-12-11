export type ScanStatus =
  | "QUEUED"
  | "VALIDATING"
  | "RUNNING"
  | "PARTIALLY_COMPLETED"
  | "COMPLETED"
  | "FAILED";

export type RiskClassification =
  | "LOW_OBSERVED_RISK"
  | "SUSPICIOUS"
  | "HIGH_RISK"
  | "INSUFFICIENT_DATA";

export type IntegrationStatus =
  | "FOUND"
  | "NO_MATCH_FOUND"
  | "UNAVAILABLE"
  | "FAILED"
  | "UNSUPPORTED"
  | "NOT_PERFORMED";

export type StageStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "FAILED" | "SKIPPED";

export interface ScanStageItem {
  stage_number: number;
  name: string;
  status: StageStatus;
  detail?: string | null;
}

export interface ScanSummary {
  id: string;
  submitted_url: string;
  normalized_url: string;
  final_destination?: string | null;
  sensitive_params_redacted: string[];
  status: ScanStatus;
  current_stage: number;
  stages: ScanStageItem[];
  risk_classification?: RiskClassification | null;
  risk_score?: number | null;
  confidence?: "HIGH" | "MEDIUM" | "LOW" | null;
  limitations: string[];
  error_summary?: string | null;
  created_at: string;
  completed_at?: string | null;
  duration_ms?: number | null;
}

export interface ScanListResponse {
  items: ScanSummary[];
  total: number;
}

export interface RedirectHopItem {
  hop_number: number;
  url: string;
  hostname: string;
  http_status?: number | null;
  location_header?: string | null;
  redirect_type?: string | null;
  resolution_status: string;
  resolved_ip?: string | null;
  ip_version?: number | null;
  latency_ms?: number | null;
  timestamp: string;
  error_detail?: string | null;
}

export interface RedirectChainResponse {
  scan_id: string;
  total_hops: number;
  redirect_count: number;
  final_destination?: string | null;
  summary_message: string;
  server_side_only_notice: string;
  hops: RedirectHopItem[];
}
