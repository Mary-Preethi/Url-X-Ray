import React from "react";
import { Shield } from "lucide-react";
import { SiteNav } from "@/components/shared/SiteNav";
import { SiteFooter } from "@/components/shared/SiteFooter";

export default function AboutPage() {
  return (
    <div className="min-h-screen flex flex-col bg-chalk text-obsidian">
      <SiteNav mode="light" />
      <main className="flex-1 optical-grid-light py-14">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="space-y-3 border-b border-obsidian/15 pb-6">
            <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              <Shield className="w-3.5 h-3.5 text-obsidian" />
              <span>Methodology, Security &amp; Limitations</span>
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em]">
              ABOUT URL X-RAY
            </h1>
            <p className="text-base text-obsidian/80 leading-relaxed">
              URL X-RAY performs controlled server-side HTTP redirect inspection, domain
              intelligence retrieval, and deterministic URL risk analysis so users can inspect
              evidence before clicking an unfamiliar link.
            </p>
          </div>

          <section id="methodology" className="space-y-2">
            <h2 className="font-display text-xl font-semibold">Security Methodology</h2>
            <p className="text-sm text-obsidian/80 leading-relaxed">
              All outbound connections validate A/AAAA addresses against non-public IP ranges and
              connect via a pinned-IP HTTP transport preserving TLS SNI and Host headers to prevent
              SSRF and DNS rebinding.
            </p>
          </section>

          <section id="limitations" className="space-y-2">
            <h2 className="font-display text-xl font-semibold">
              Limitations &amp; Non-Guarantees
            </h2>
            <p className="text-sm text-obsidian/80 leading-relaxed">
              URL X-RAY inspects server-side HTTP redirects only. It does not execute destination
              JavaScript, render DOM pages inside a sandboxed browser, or download target files. A
              low observed risk score never guarantees that a destination is safe.
            </p>
          </section>

          <section id="privacy" className="space-y-2">
            <h2 className="font-display text-xl font-semibold">Privacy &amp; Retention Policy</h2>
            <p className="text-sm text-obsidian/80 leading-relaxed">
              Sensitive query parameters (such as tokens, session IDs, passwords, and signatures)
              are masked to <code>[REDACTED]</code> across logs, database persistence, API
              responses, reports, and UI state.
            </p>
          </section>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
