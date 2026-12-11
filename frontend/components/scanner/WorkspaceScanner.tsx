"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Activity,
  Copy,
  Crosshair,
  Eraser,
  ExternalLink,
  Lock,
  Play,
  RefreshCw,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { validateAndRedactUrlInput } from "@/lib/url-privacy";
import {
  createScan,
  deleteScan,
  getScan,
  getScanRedirects,
  listScans,
} from "@/lib/api";
import { useScanDraft } from "@/components/shared/ScanDraftContext";
import { useToast } from "@/components/shared/ToastProvider";
import type {
  RedirectChainResponse,
  ScanStageItem,
  ScanSummary,
} from "@/types/scan";
import {
  DEFAULT_INVESTIGATION_STAGES,
  ScanProgressInstrument,
} from "./ScanProgressInstrument";
import { RedirectChainExplorer } from "@/components/redirect/RedirectChainExplorer";

const EXAMPLE_INPUTS = [
  {
    label: "Reserved IANA Domain",
    url: "https://example.com",
  },
  {
    label: "IANA Redirect Example",
    url: "https://httpbingo.org/redirect/2",
  },
  {
    label: "Privacy Redaction Demo",
    url: "https://example.com/?token=secret_demo_value&sig=a1b2c3&ref=mail",
  },
];

const TERMINAL_STATUSES = new Set(["COMPLETED", "PARTIALLY_COMPLETED", "FAILED"]);

interface WorkspaceScannerProps {
  initialScanId?: string;
}

export function WorkspaceScanner({ initialScanId }: WorkspaceScannerProps) {
  const { consumeDraftUrl } = useScanDraft();
  const { notify } = useToast();

  const [urlInput, setUrlInput] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [redactedDisplay, setRedactedDisplay] = useState<string | null>(null);
  const [redactedKeys, setRedactedKeys] = useState<string[]>([]);

  const [activeScan, setActiveScan] = useState<ScanSummary | null>(null);
  const [redirectChain, setRedirectChain] = useState<RedirectChainResponse | null>(null);
  const [history, setHistory] = useState<ScanSummary[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const res = await listScans(10);
      setHistory(res.items);
    } catch {
      // Backend may be offline during isolated UI checks
    }
  }, []);

  const loadScanDetails = useCallback(
    async (scanId: string) => {
      try {
        const scan = await getScan(scanId);
        setActiveScan(scan);
        if (TERMINAL_STATUSES.has(scan.status) || scan.current_stage >= 2) {
          try {
            const chain = await getScanRedirects(scanId);
            setRedirectChain(chain);
          } catch {
            // Redirects may not exist yet
          }
        }
        if (TERMINAL_STATUSES.has(scan.status)) {
          stopPolling();
          refreshHistory();
        }
      } catch (err) {
        stopPolling();
        const message = err instanceof Error ? err.message : "Failed to load scan.";
        notify(message, "error");
      }
    },
    [notify, refreshHistory, stopPolling]
  );

  const startPolling = useCallback(
    (scanId: string) => {
      stopPolling();
      loadScanDetails(scanId);
      pollTimerRef.current = setInterval(() => {
        loadScanDetails(scanId);
      }, 750);
    },
    [loadScanDetails, stopPolling]
  );

  const submitUrlToBackend = useCallback(
    async (rawUrl: string) => {
      const check = validateAndRedactUrlInput(rawUrl);
      if (!check.valid) {
        setValidationError(check.error ?? "Invalid URL.");
        setRedactedDisplay(null);
        setRedactedKeys([]);
        notify(check.error ?? "URL validation failed", "error");
        return;
      }

      setValidationError(null);
      setRedactedDisplay(check.redactedDisplay ?? null);
      setRedactedKeys(check.redactedParams);
      setSubmitting(true);
      setRedirectChain(null);

      try {
        const created = await createScan(rawUrl.trim());
        setActiveScan(created);
        notify("Scan queued in durable PostgreSQL/DB worker.");
        startPolling(created.id);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Scan submission failed.";
        setValidationError(message);
        notify(message, "error");
      } finally {
        setSubmitting(false);
      }
    },
    [notify, startPolling]
  );

  useEffect(() => {
    refreshHistory();
    if (initialScanId) {
      startPolling(initialScanId);
      return () => stopPolling();
    }

    const draft = consumeDraftUrl();
    if (draft) {
      setUrlInput(draft);
      submitUrlToBackend(draft);
    }
    return () => stopPolling();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialScanId]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    await submitUrlToBackend(urlInput);
  };

  const handleClear = () => {
    stopPolling();
    setUrlInput("");
    setValidationError(null);
    setRedactedDisplay(null);
    setRedactedKeys([]);
    setActiveScan(null);
    setRedirectChain(null);
  };

  const handleCopyRedacted = async () => {
    const target =
      activeScan?.normalized_url ||
      redactedDisplay ||
      validateAndRedactUrlInput(urlInput).redactedDisplay;
    if (!target) {
      notify("Enter a valid URL before copying.", "error");
      return;
    }
    try {
      await navigator.clipboard.writeText(target);
      notify("Copied privacy-redacted URL to clipboard.");
    } catch {
      notify("Clipboard access unavailable.", "error");
    }
  };

  const handleDeleteScan = async (scanId: string) => {
    try {
      await deleteScan(scanId);
      if (activeScan?.id === scanId) {
        setActiveScan(null);
        setRedirectChain(null);
      }
      await refreshHistory();
      notify("Scan deleted permanently.");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  const stages: ScanStageItem[] =
    activeScan?.stages && activeScan.stages.length > 0
      ? activeScan.stages
      : DEFAULT_INVESTIGATION_STAGES;

  const statusLabel = activeScan
    ? `${activeScan.status} // STAGE 0${activeScan.current_stage}`
    : "IDLE // AWAITING TARGET";

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-obsidian text-cool-silver optical-grid-dark">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 lg:py-10 space-y-6">
        {/* Workspace Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-cool-silver/15 pb-5">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.16em] text-phosphor-lime">
              <Activity className="w-3.5 h-3.5" />
              <span>Forensic Workstation · Investigation Mode</span>
            </div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-[-0.02em]">
              URL INVESTIGATION WORKSPACE
            </h1>
          </div>
          <div className="flex items-center gap-2 font-mono text-[11px] text-graphite">
            <Lock className="w-3.5 h-3.5 text-phosphor-lime" />
            <span>Pinned-IP server-side probing · Zero automatic browser navigation</span>
          </div>
        </div>

        {/* URL Submission Instrument */}
        <section
          aria-label="URL submission"
          className="bg-obsidian-elevated border border-cool-silver/20 p-5 sm:p-6 space-y-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label
              htmlFor="workspace-url-input"
              className="font-mono text-xs uppercase tracking-[0.14em] text-cool-silver flex items-center gap-2"
            >
              <Crosshair className="w-4 h-4 text-phosphor-lime" />
              <span>Target URL Submission</span>
            </label>
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-graphite">
              Max 2048 chars · HTTP/HTTPS only · Credentials blocked
            </span>
          </div>

          <form onSubmit={handleAnalyze} noValidate className="space-y-3">
            <div className="flex flex-col lg:flex-row gap-2.5">
              <input
                id="workspace-url-input"
                type="url"
                value={urlInput}
                onChange={(e) => {
                  setUrlInput(e.target.value);
                  if (validationError) setValidationError(null);
                }}
                placeholder="Paste a URL to investigate (e.g. https://example.com)..."
                autoComplete="off"
                spellCheck={false}
                className="flex-1 bg-obsidian border border-cool-silver/25 px-4 py-3 font-mono text-sm text-cool-silver placeholder:text-graphite focus:border-phosphor-lime focus:outline-none"
              />
              <div className="flex flex-wrap sm:flex-nowrap gap-2">
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-5 py-3 bg-phosphor-lime text-obsidian font-mono text-xs font-semibold uppercase tracking-[0.14em] hover:bg-phosphor-lime/90 disabled:opacity-60 transition-colors"
                >
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>{submitting ? "Queueing..." : "Analyze"}</span>
                </button>
                <button
                  type="button"
                  onClick={handleCopyRedacted}
                  className="inline-flex items-center justify-center gap-1.5 px-3.5 py-3 border border-cool-silver/20 bg-obsidian text-cool-silver font-mono text-xs uppercase tracking-[0.12em] hover:border-cool-silver/50 transition-colors"
                  title="Copy privacy-redacted URL"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>Copy</span>
                </button>
                <button
                  type="button"
                  onClick={handleClear}
                  className="inline-flex items-center justify-center gap-1.5 px-3.5 py-3 border border-cool-silver/20 bg-obsidian text-graphite font-mono text-xs uppercase tracking-[0.12em] hover:text-cool-silver hover:border-cool-silver/50 transition-colors"
                >
                  <Eraser className="w-3.5 h-3.5" />
                  <span>Clear</span>
                </button>
              </div>
            </div>

            {validationError && (
              <div
                role="alert"
                className="flex items-start gap-2.5 p-3 border border-threat-red bg-threat-red/10 text-xs font-mono text-threat-red"
              >
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{validationError}</span>
              </div>
            )}

            {(activeScan?.normalized_url || redactedDisplay) && (
              <div className="p-3 border border-cool-silver/15 bg-obsidian space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-graphite">
                  <span>Privacy-Safe Canonical Target</span>
                  {(activeScan?.sensitive_params_redacted?.length || redactedKeys.length) > 0 && (
                    <span className="text-phosphor-lime">
                      Masked sensitive keys:{" "}
                      {(activeScan?.sensitive_params_redacted?.length
                        ? activeScan.sensitive_params_redacted
                        : redactedKeys
                      ).join(", ")}
                    </span>
                  )}
                </div>
                <div className="font-mono text-xs text-cool-silver break-all">
                  {activeScan?.normalized_url || redactedDisplay}
                </div>
              </div>
            )}
          </form>

          {/* Safe Example Inputs */}
          <div className="pt-2 border-t border-cool-silver/10 flex flex-wrap items-center gap-2">
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-graphite mr-1">
              Example Inputs:
            </span>
            {EXAMPLE_INPUTS.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => {
                  setUrlInput(ex.url);
                  setValidationError(null);
                  const check = validateAndRedactUrlInput(ex.url);
                  setRedactedDisplay(check.redactedDisplay ?? null);
                  setRedactedKeys(check.redactedParams);
                }}
                className="px-2.5 py-1 border border-cool-silver/15 bg-obsidian text-[11px] font-mono text-cool-silver/85 hover:border-phosphor-lime/60 hover:text-phosphor-lime transition-colors"
              >
                {ex.label}
              </button>
            ))}
          </div>
        </section>

        {/* 8-Stage Progress Instrument */}
        <ScanProgressInstrument stages={stages} statusLabel={statusLabel} />

        {/* Active Scan Summary Banner */}
        {activeScan && (
          <div className="bg-obsidian-elevated border border-cool-silver/20 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-graphite">
                SCAN ID // {activeScan.id}
              </div>
              <div className="font-mono text-xs text-cool-silver">
                Final destination:{" "}
                <span className="text-phosphor-lime break-all">
                  {activeScan.final_destination ?? "Not resolved"}
                </span>
              </div>
              {activeScan.duration_ms !== null && activeScan.duration_ms !== undefined && (
                <div className="font-mono text-[11px] text-graphite">
                  Completed in {activeScan.duration_ms} ms · Status: {activeScan.status}
                </div>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2 shrink-0">
              <Link
                href={`/scan/${activeScan.id}`}
                className="inline-flex items-center gap-1.5 px-3 py-2 border border-cool-silver/25 bg-obsidian text-xs font-mono text-cool-silver hover:border-phosphor-lime"
              >
                <span>Open Scan Permalink</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </Link>
              <button
                type="button"
                onClick={() => loadScanDetails(activeScan.id)}
                className="inline-flex items-center gap-1.5 px-3 py-2 border border-cool-silver/25 bg-obsidian text-xs font-mono text-cool-silver hover:border-phosphor-lime"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Refresh</span>
              </button>
            </div>
          </div>
        )}

        {/* Redirect Chain Explorer + Recent Scan History */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-8 space-y-6">
            {redirectChain ? (
              <RedirectChainExplorer chain={redirectChain} />
            ) : (
              <div className="bg-obsidian-elevated border border-cool-silver/15 p-6 space-y-3">
                <span className="font-mono text-xs uppercase tracking-[0.14em] text-cool-silver">
                  Redirect Intelligence
                </span>
                <p className="text-sm text-cool-silver/75 leading-relaxed">
                  Submit a URL above to execute server-side pinned-IP redirect inspection. Each
                  hop is validated independently against SSRF IP rules without opening the
                  destination in your browser.
                </p>
              </div>
            )}

            {activeScan && activeScan.limitations.length > 0 && (
              <div className="bg-obsidian-elevated border border-cool-silver/15 p-5 space-y-2">
                <div className="font-mono text-[11px] uppercase tracking-[0.14em] text-graphite">
                  Scope &amp; Honest Limitations
                </div>
                <ul className="space-y-1.5 text-xs font-mono text-cool-silver/80 list-disc pl-4">
                  {activeScan.limitations.map((lim) => (
                    <li key={lim}>{lim}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <aside className="lg:col-span-4 bg-obsidian-elevated border border-cool-silver/15 p-5 space-y-3">
            <div className="flex items-center justify-between border-b border-cool-silver/15 pb-3">
              <span className="font-mono text-xs uppercase tracking-[0.14em] text-cool-silver">
                Recent Scan History
              </span>
              <button
                type="button"
                onClick={refreshHistory}
                aria-label="Refresh scan history"
                className="text-graphite hover:text-phosphor-lime"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>

            {history.length === 0 ? (
              <div className="py-6 text-center space-y-2 border border-dashed border-cool-silver/15 bg-obsidian/50 px-4">
                <p className="font-mono text-xs text-cool-silver/70">
                  No persisted investigations yet.
                </p>
                <p className="font-mono text-[11px] text-graphite">
                  Submitted URLs appear here with privacy-masked query parameters.
                </p>
              </div>
            ) : (
              <ul className="space-y-2">
                {history.map((item) => (
                  <li
                    key={item.id}
                    className={`p-3 border transition-colors ${
                      activeScan?.id === item.id
                        ? "border-phosphor-lime/60 bg-obsidian"
                        : "border-cool-silver/15 bg-obsidian/60 hover:border-cool-silver/35"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => startPolling(item.id)}
                        className="text-left min-w-0 flex-1 space-y-1"
                      >
                        <div className="font-mono text-xs text-cool-silver truncate">
                          {item.normalized_url}
                        </div>
                        <div className="flex items-center gap-2 font-mono text-[10px] text-graphite">
                          <span className="text-phosphor-lime">{item.status}</span>
                          <span>·</span>
                          <span>{new Date(item.created_at).toLocaleTimeString()}</span>
                        </div>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteScan(item.id)}
                        aria-label={`Delete scan ${item.id}`}
                        className="p-1.5 text-graphite hover:text-threat-red shrink-0"
                        title="Delete scan"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </aside>
        </div>
      </div>
    </div>
  );
}
