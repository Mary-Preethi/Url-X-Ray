"use client";

import React from "react";
import { CheckCircle2, Circle, AlertTriangle, Loader2, MinusCircle } from "lucide-react";
import type { ScanStageItem } from "@/types/scan";

export const DEFAULT_INVESTIGATION_STAGES: ScanStageItem[] = [
  { stage_number: 1, name: "URL validation", status: "PENDING" },
  { stage_number: 2, name: "Redirect investigation", status: "PENDING" },
  { stage_number: 3, name: "Domain intelligence retrieval", status: "PENDING" },
  { stage_number: 4, name: "DNS and TLS inspection", status: "PENDING" },
  { stage_number: 5, name: "Threat reputation lookup", status: "PENDING" },
  { stage_number: 6, name: "URL pattern analysis", status: "PENDING" },
  { stage_number: 7, name: "Risk assessment", status: "PENDING" },
  { stage_number: 8, name: "Explanation generation", status: "PENDING" },
];

function StageIcon({ status }: { status: ScanStageItem["status"] }) {
  switch (status) {
    case "COMPLETED":
      return <CheckCircle2 className="w-4 h-4 text-phosphor-lime shrink-0" />;
    case "IN_PROGRESS":
      return <Loader2 className="w-4 h-4 text-phosphor-lime animate-spin shrink-0" />;
    case "FAILED":
      return <AlertTriangle className="w-4 h-4 text-threat-red shrink-0" />;
    case "SKIPPED":
      return <MinusCircle className="w-4 h-4 text-graphite shrink-0" />;
    default:
      return <Circle className="w-4 h-4 text-graphite/60 shrink-0" />;
  }
}

interface ScanProgressInstrumentProps {
  stages: ScanStageItem[];
  statusLabel: string;
}

export function ScanProgressInstrument({
  stages,
  statusLabel,
}: ScanProgressInstrumentProps) {
  return (
    <div className="bg-obsidian-elevated border border-cool-silver/15 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-cool-silver/15 pb-3">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-graphite block">
            Telemetry Instrument
          </span>
          <h2 className="font-display text-sm font-semibold text-cool-silver tracking-wide">
            8-STAGE INVESTIGATION PIPELINE
          </h2>
        </div>
        <span className="font-mono text-[11px] uppercase tracking-[0.14em] px-2.5 py-1 border border-cool-silver/20 text-cool-silver bg-obsidian">
          {statusLabel}
        </span>
      </div>

      <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {stages.map((stage) => {
          const isActive = stage.status === "IN_PROGRESS";
          const isFailed = stage.status === "FAILED";
          const isDone = stage.status === "COMPLETED";

          return (
            <li
              key={stage.stage_number}
              className={`p-3 border transition-colors ${
                isActive
                  ? "border-phosphor-lime bg-phosphor-lime/5"
                  : isFailed
                    ? "border-threat-red/60 bg-threat-red/10"
                    : isDone
                      ? "border-cool-silver/30 bg-obsidian"
                      : "border-cool-silver/10 bg-obsidian/60"
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="font-mono text-[10px] text-graphite">
                  STAGE 0{stage.stage_number}
                </span>
                <StageIcon status={stage.status} />
              </div>
              <div className="font-mono text-xs text-cool-silver font-medium">
                {stage.name}
              </div>
              <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-graphite mt-1">
                {stage.status}
              </div>
              {stage.detail && (
                <p className="font-mono text-[11px] text-cool-silver/75 mt-1.5 leading-snug">
                  {stage.detail}
                </p>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
