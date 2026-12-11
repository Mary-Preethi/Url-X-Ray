"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  ArrowDown,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Globe,
  Info,
  Route,
  ShieldAlert,
} from "lucide-react";
import type { RedirectChainResponse, RedirectHopItem } from "@/types/scan";
import { useToast } from "@/components/shared/ToastProvider";

interface RedirectChainExplorerProps {
  chain: RedirectChainResponse;
}

function getNodeVisuals(hop: RedirectHopItem, index: number, total: number) {
  const isBlockedOrFailed = [
    "BLOCKED_SSRF",
    "DNS_FAILED",
    "TIMEOUT",
    "CONNECTION_FAILED",
    "MALFORMED_LOCATION",
    "REDIRECT_LOOP",
    "INVALID_TARGET",
  ].includes(hop.resolution_status);

  if (isBlockedOrFailed) {
    return {
      border: "border-threat-red bg-threat-red/10",
      badge: "border-threat-red text-threat-red bg-threat-red/10",
      roleLabel: "FAILED / BLOCKED HOP",
      icon: ShieldAlert,
    };
  }
  if (hop.resolution_status === "FINAL_DESTINATION" || hop.resolution_status === "OVERSIZED_RESPONSE" || hop.resolution_status === "RESTRICTED_CONTENT_TYPE") {
    return {
      border: "border-phosphor-lime/60 bg-obsidian",
      badge: "border-phosphor-lime/60 text-phosphor-lime bg-phosphor-lime/10",
      roleLabel: index === 0 ? "DIRECT DESTINATION" : "FINAL DESTINATION",
      icon: CheckCircle2,
    };
  }
  if (index === 0) {
    return {
      border: "border-cool-silver/40 bg-obsidian",
      badge: "border-cool-silver/40 text-cool-silver bg-cool-silver/10",
      roleLabel: "SUBMITTED ORIGIN",
      icon: Globe,
    };
  }
  return {
    border: "border-cool-silver/25 bg-obsidian-surface",
    badge: "border-cool-silver/30 text-cool-silver bg-obsidian",
    roleLabel: index === total - 1 ? "LAST OBSERVED HOP" : "INTERMEDIATE REDIRECT",
    icon: Route,
  };
}

export function RedirectChainExplorer({ chain }: RedirectChainExplorerProps) {
  const { notify } = useToast();
  const [expandedHops, setExpandedHops] = useState<Record<number, boolean>>({ 1: true });

  const toggleHop = (hopNumber: number) => {
    setExpandedHops((prev) => ({ ...prev, [hopNumber]: !prev[hopNumber] }));
  };

  const handleCopy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      notify("Copied redacted hop URL to clipboard.");
    } catch {
      notify("Clipboard unavailable.", "error");
    }
  };

  return (
    <section
      aria-label="Redirect Chain Explorer"
      className="bg-obsidian-elevated border border-cool-silver/15 p-5 sm:p-6 space-y-5"
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-cool-silver/15 pb-4">
        <div className="space-y-1">
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-phosphor-lime">
            Redirect Intelligence // Hop Trace
          </span>
          <h2 className="font-display text-lg font-semibold text-cool-silver">
            REDIRECT CHAIN EXPLORER
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
          <span className="px-2.5 py-1 border border-cool-silver/20 bg-obsidian text-cool-silver">
            HOPS: {chain.total_hops}
          </span>
          <span className="px-2.5 py-1 border border-cool-silver/20 bg-obsidian text-cool-silver">
            REDIRECTS: {chain.redirect_count}
          </span>
        </div>
      </div>

      <div className="p-3.5 border border-cool-silver/15 bg-obsidian flex items-start gap-2.5">
        <Info className="w-4 h-4 text-phosphor-lime shrink-0 mt-0.5" />
        <div className="space-y-1 text-xs">
          <p className="font-mono text-cool-silver">{chain.summary_message}</p>
          <p className="font-mono text-[11px] text-graphite">
            {chain.server_side_only_notice}
          </p>
        </div>
      </div>

      {chain.hops.length === 0 ? (
        <div className="p-6 border border-dashed border-cool-silver/20 text-center font-mono text-xs text-graphite">
          No redirect hops recorded yet.
        </div>
      ) : (
        <div className="space-y-2.5">
          {chain.hops.map((hop, idx) => {
            const visuals = getNodeVisuals(hop, idx, chain.hops.length);
            const Icon = visuals.icon;
            const isExpanded = Boolean(expandedHops[hop.hop_number]);

            return (
              <div key={hop.hop_number} className="space-y-2">
                <div className={`border p-4 transition-colors ${visuals.border}`}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <div className="w-7 h-7 border border-cool-silver/20 bg-obsidian-elevated flex items-center justify-center font-mono text-xs text-phosphor-lime shrink-0">
                        {String(hop.hop_number).padStart(2, "0")}
                      </div>
                      <div className="min-w-0 flex-1 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 border font-mono text-[10px] uppercase tracking-[0.12em] ${visuals.badge}`}
                          >
                            <Icon className="w-3 h-3" />
                            <span>{visuals.roleLabel}</span>
                          </span>
                          {hop.http_status !== null && hop.http_status !== undefined && (
                            <span className="px-2 py-0.5 border border-cool-silver/20 bg-obsidian-elevated font-mono text-[10px] text-cool-silver">
                              HTTP {hop.http_status}
                            </span>
                          )}
                          {hop.redirect_type && (
                            <span className="font-mono text-[10px] text-graphite">
                              {hop.redirect_type}
                            </span>
                          )}
                        </div>
                        <div className="font-mono text-sm font-medium text-cool-silver break-all">
                          {hop.hostname}
                        </div>
                        <div className="font-mono text-xs text-cool-silver/70 truncate">
                          {hop.url}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      <button
                        type="button"
                        onClick={() => handleCopy(hop.url)}
                        aria-label={`Copy URL for hop ${hop.hop_number}`}
                        className="p-2 border border-cool-silver/20 bg-obsidian-elevated text-cool-silver/80 hover:text-phosphor-lime hover:border-phosphor-lime/50"
                        title="Copy redacted URL"
                      >
                        <Copy className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => toggleHop(hop.hop_number)}
                        aria-expanded={isExpanded}
                        aria-label={`Toggle details for hop ${hop.hop_number}`}
                        className="inline-flex items-center gap-1 px-2.5 py-2 border border-cool-silver/20 bg-obsidian-elevated font-mono text-[10px] uppercase tracking-[0.12em] text-cool-silver hover:border-phosphor-lime/50"
                      >
                        <span>{isExpanded ? "Hide" : "Inspect"}</span>
                        {isExpanded ? (
                          <ChevronUp className="w-3.5 h-3.5" />
                        ) : (
                          <ChevronDown className="w-3.5 h-3.5" />
                        )}
                      </button>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="mt-4 pt-3 border-t border-cool-silver/15 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs font-mono">
                      <div className="sm:col-span-2 lg:col-span-4 space-y-1">
                        <div className="text-[10px] uppercase text-graphite">
                          Full Redacted Request URL
                        </div>
                        <div className="p-2 bg-obsidian-elevated border border-cool-silver/10 text-cool-silver break-all">
                          {hop.url}
                        </div>
                      </div>
                      {hop.location_header && (
                        <div className="sm:col-span-2 lg:col-span-4 space-y-1">
                          <div className="text-[10px] uppercase text-graphite">
                            Location Header Target
                          </div>
                          <div className="p-2 bg-obsidian-elevated border border-cool-silver/10 text-phosphor-lime break-all">
                            {hop.location_header}
                          </div>
                        </div>
                      )}
                      <div>
                        <div className="text-[10px] uppercase text-graphite">Resolution</div>
                        <div className="text-cool-silver mt-0.5">{hop.resolution_status}</div>
                      </div>
                      <div>
                        <div className="text-[10px] uppercase text-graphite">Pinned Peer IP</div>
                        <div className="text-cool-silver mt-0.5">
                          {hop.resolved_ip
                            ? `${hop.resolved_ip}${hop.ip_version ? ` (IPv${hop.ip_version})` : ""}`
                            : "Not connected"}
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] uppercase text-graphite">Hop Latency</div>
                        <div className="text-cool-silver mt-0.5">
                          {hop.latency_ms !== null && hop.latency_ms !== undefined
                            ? `${hop.latency_ms} ms`
                            : "—"}
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] uppercase text-graphite">Timestamp (UTC)</div>
                        <div className="text-cool-silver mt-0.5">
                          {new Date(hop.timestamp).toISOString()}
                        </div>
                      </div>
                      {hop.error_detail && (
                        <div className="sm:col-span-2 lg:col-span-4 p-2.5 border border-threat-red/50 bg-threat-red/10 text-threat-red flex items-start gap-2">
                          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                          <span>{hop.error_detail}</span>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {idx < chain.hops.length - 1 && (
                  <div className="flex items-center gap-2 pl-5 py-0.5 font-mono text-[10px] text-graphite">
                    <ArrowDown className="w-3.5 h-3.5 text-phosphor-lime" />
                    <span>
                      Next hop validated independently ({hop.redirect_type ?? "Redirect"})
                    </span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
