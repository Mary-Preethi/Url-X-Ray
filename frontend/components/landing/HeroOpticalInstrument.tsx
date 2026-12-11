"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Crosshair, Lock, ShieldAlert } from "lucide-react";
import { validateAndRedactUrlInput } from "@/lib/url-privacy";
import { useScanDraft } from "@/components/shared/ScanDraftContext";

export function HeroOpticalInstrument() {
  const router = useRouter();
  const { setDraftUrl } = useScanDraft();
  const [inputUrl, setInputUrl] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [redactedNotice, setRedactedNotice] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const validation = validateAndRedactUrlInput(inputUrl);
    if (!validation.valid) {
      setErrorMsg(validation.error ?? "Invalid URL.");
      setRedactedNotice(null);
      return;
    }
    setErrorMsg(null);
    if (validation.redactedParams.length > 0) {
      setRedactedNotice(
        `Sensitive query parameters (${validation.redactedParams.join(", ")}) will be masked before storage and display.`
      );
    }
    setDraftUrl(inputUrl.trim());
    router.push("/scan");
  };

  return (
    <section className="relative bg-chalk text-obsidian optical-grid-light border-b border-obsidian/15 overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 lg:py-20">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-8 items-start">
          {/* Left Column: Editorial & Submission Instrument */}
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-2.5 py-1 border border-obsidian/20 bg-cool-silver/60 font-mono text-[11px] uppercase tracking-[0.16em]">
              <span className="w-2 h-2 rounded-full bg-phosphor-lime border border-obsidian/40" />
              <span>Optical Link Forensics · Server-Side Inspection</span>
            </div>

            <div className="space-y-3">
              <h1 className="font-display text-4xl sm:text-5xl lg:text-[56px] font-bold tracking-[-0.03em] leading-[1.02] text-obsidian">
                THE LINK IS ONLY THE SURFACE.
              </h1>
              <p className="font-display text-xl sm:text-2xl font-medium text-graphite tracking-[-0.01em]">
                See beyond the link.
              </p>
            </div>

            <p className="text-base sm:text-lg text-obsidian/80 max-w-2xl leading-relaxed">
              Uncover hidden redirects, investigate suspicious domains and understand the risks
              behind any URL — before you visit it.
            </p>

            {/* Integrated Optical URL Input */}
            <form
              onSubmit={handleSubmit}
              noValidate
              className="bg-obsidian text-cool-silver p-4 sm:p-5 border border-obsidian shadow-sm space-y-3"
            >
              <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-[0.16em] text-graphite">
                <span className="flex items-center gap-1.5">
                  <Crosshair className="w-3.5 h-3.5 text-phosphor-lime" />
                  Optical Target Input
                </span>
                <span>HTTP / HTTPS ONLY</span>
              </div>

              <div className="flex flex-col sm:flex-row gap-2.5">
                <label htmlFor="hero-url-input" className="sr-only">
                  Paste a URL to investigate
                </label>
                <input
                  id="hero-url-input"
                  type="url"
                  value={inputUrl}
                  onChange={(e) => {
                    setInputUrl(e.target.value);
                    if (errorMsg) setErrorMsg(null);
                  }}
                  placeholder="Paste a URL to investigate..."
                  autoComplete="off"
                  spellCheck={false}
                  className="flex-1 bg-obsidian-elevated border border-cool-silver/20 px-3.5 py-3 font-mono text-sm text-cool-silver placeholder:text-graphite focus:border-phosphor-lime focus:outline-none"
                />
                <button
                  type="submit"
                  className="inline-flex items-center justify-center gap-2 px-5 py-3 bg-phosphor-lime text-obsidian font-mono text-xs font-semibold uppercase tracking-[0.14em] hover:bg-phosphor-lime/90 transition-colors shrink-0"
                >
                  <span>INSPECT A LINK</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>

              {errorMsg && (
                <div
                  role="alert"
                  className="flex items-start gap-2 text-xs font-mono text-threat-red bg-threat-red/10 border border-threat-red/40 px-3 py-2"
                >
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{errorMsg}</span>
                </div>
              )}

              {redactedNotice && (
                <p className="text-[11px] font-mono text-phosphor-lime">{redactedNotice}</p>
              )}

              <div className="flex items-start gap-2 pt-1 text-[11px] font-mono text-cool-silver/70">
                <Lock className="w-3.5 h-3.5 text-phosphor-lime shrink-0 mt-0.5" />
                <span>
                  Inspection is performed server-side. The destination is not opened directly in
                  your browser.
                </span>
              </div>
            </form>

            <div className="flex flex-wrap items-center gap-4 pt-1">
              <Link
                href="/scan"
                className="inline-flex items-center gap-2 px-4 py-2.5 bg-obsidian text-chalk font-mono text-xs uppercase tracking-[0.13em] hover:bg-obsidian/90 transition-colors"
              >
                <span>Open Investigation Workspace</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 px-4 py-2.5 border border-obsidian/25 text-obsidian font-mono text-xs uppercase tracking-[0.13em] hover:border-obsidian transition-colors"
              >
                <span>EXPLORE THE TECHNOLOGY</span>
              </a>
            </div>
          </div>

          {/* Right Column: Custom Optical Scanning Reticle Instrument */}
          <div className="lg:col-span-5">
            <div className="bg-obsidian text-cool-silver border border-obsidian p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-cool-silver/15 pb-3">
                <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-phosphor-lime">
                  OPTICAL RETICLE // SPECIMEN TRACE
                </span>
                <span className="font-mono text-[10px] text-graphite">
                  ILLUSTRATIVE EXAMPLE
                </span>
              </div>

              {/* SVG Optical Aperture + Animated Scan Beam */}
              <div className="relative bg-obsidian-elevated border border-cool-silver/10 p-4 overflow-hidden">
                <motion.div
                  aria-hidden="true"
                  className="absolute inset-x-0 h-[2px] bg-phosphor-lime/80 shadow-[0_0_12px_rgba(199,240,90,0.6)] pointer-events-none"
                  animate={{ top: ["8%", "88%", "8%"] }}
                  transition={{ duration: 5.5, repeat: Infinity, ease: "easeInOut" }}
                />

                <svg
                  viewBox="0 0 360 210"
                  className="w-full h-auto"
                  role="img"
                  aria-label="Illustrative optical URL inspection diagram showing a shortened link unwrapped into redirect, DNS, TLS, and risk layers"
                >
                  {/* Precision grid ticks */}
                  <line x1="16" y1="32" x2="344" y2="32" stroke="#E5E8E7" strokeOpacity="0.15" />
                  <line x1="16" y1="105" x2="344" y2="105" stroke="#E5E8E7" strokeOpacity="0.1" strokeDasharray="3 3" />
                  <line x1="16" y1="178" x2="344" y2="178" stroke="#E5E8E7" strokeOpacity="0.15" />

                  {/* Reticle Circle */}
                  <circle cx="88" cy="105" r="52" fill="none" stroke="#E5E8E7" strokeOpacity="0.22" strokeWidth="1" />
                  <circle cx="88" cy="105" r="34" fill="none" stroke="#C7F05A" strokeOpacity="0.7" strokeWidth="1.25" strokeDasharray="4 3" />
                  <circle cx="88" cy="105" r="4" fill="#C7F05A" />
                  <path d="M88 42 V58 M88 152 V168 M25 105 H41 M135 105 H151" stroke="#E5E8E7" strokeOpacity="0.45" strokeWidth="1" />

                  {/* Beam Splitter Lines */}
                  <path d="M140 105 L188 54 H340" fill="none" stroke="#C7F05A" strokeWidth="1.25" strokeOpacity="0.85" />
                  <path d="M140 105 L188 105 H340" fill="none" stroke="#E5E8E7" strokeWidth="1" strokeOpacity="0.45" />
                  <path d="M140 105 L188 156 H340" fill="none" stroke="#E34C45" strokeWidth="1.25" strokeOpacity="0.85" />

                  {/* Layer Callouts */}
                  <text x="194" y="47" fill="#C7F05A" fontSize="9" fontFamily="monospace">
                    01 / 302 REDIRECT HOP
                  </text>
                  <text x="194" y="68" fill="#E5E8E7" fontSize="9.5" fontFamily="monospace">
                    short.example -&gt; relay.net
                  </text>

                  <text x="194" y="98" fill="#737C80" fontSize="9" fontFamily="monospace">
                    02 / RDAP + DNS + TLS SNI
                  </text>
                  <text x="194" y="119" fill="#E5E8E7" fontSize="9.5" fontFamily="monospace">
                    Age: 14d · Pinned IPv4 Verified
                  </text>

                  <text x="194" y="149" fill="#E34C45" fontSize="9" fontFamily="monospace">
                    03 / PATTERN SIGNAL
                  </text>
                  <text x="194" y="170" fill="#E5E8E7" fontSize="9.5" fontFamily="monospace">
                    Lookalike portal path detected
                  </text>
                </svg>
              </div>

              <div className="grid grid-cols-3 gap-2 text-[10px] font-mono">
                <div className="border border-cool-silver/15 p-2 bg-obsidian-elevated">
                  <div className="text-graphite">ISOLATION</div>
                  <div className="text-cool-silver mt-0.5">PINNED IP</div>
                </div>
                <div className="border border-cool-silver/15 p-2 bg-obsidian-elevated">
                  <div className="text-graphite">EXECUTION</div>
                  <div className="text-cool-silver mt-0.5">NO JS / DL</div>
                </div>
                <div className="border border-cool-silver/15 p-2 bg-obsidian-elevated">
                  <div className="text-graphite">PRIVACY</div>
                  <div className="text-phosphor-lime mt-0.5">REDACTED</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
