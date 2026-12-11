import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Cpu,
  Globe,
  LockOpen,
  Route,
  ScanSearch,
  ShieldCheck,
} from "lucide-react";

const CAPABILITIES = [
  {
    icon: Route,
    title: "Redirect Intelligence",
    code: "MOD-01",
    desc: "Follows server-side 301/302/303/307/308 redirects hop by hop via an SSRF-hardened pinned-IP transport with loop detection and a 10-hop safety ceiling.",
  },
  {
    icon: Globe,
    title: "Domain Intelligence",
    code: "MOD-02",
    desc: "Queries RDAP registration age, registrar metadata, A/AAAA/MX/NS/TXT/CNAME DNS records, and SNI-verified TLS certificates—explicitly distinguishing missing lookups from clean results.",
  },
  {
    icon: ShieldCheck,
    title: "Threat Intelligence",
    code: "MOD-03",
    desc: "Integrates pluggable threat-reputation providers such as Google Safe Browsing while never reporting an unavailable or unconfigured provider as safe.",
  },
  {
    icon: ScanSearch,
    title: "URL Structure Analysis",
    code: "MOD-04",
    desc: "Deterministically inspects IP-based hosts, Punycode/IDN lookalikes, embedded credentials, excessive subdomains, unusual ports, and parameter obfuscation.",
  },
  {
    icon: Cpu,
    title: "Explainable AI",
    code: "MOD-05",
    desc: "Synthesizes verified technical evidence into clear guidance via Gemini—with strict anti-hallucination guardrails and a deterministic fallback when AI is unavailable.",
  },
];

export function CapabilitiesAndTrustSection() {
  return (
    <>
      {/* Investigation Capabilities */}
      <section className="bg-cool-silver/35 text-obsidian border-b border-obsidian/15 py-16 lg:py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="space-y-2 max-w-2xl">
            <div className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              Technical Modules
            </div>
            <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em]">
              INVESTIGATION CAPABILITIES
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {CAPABILITIES.map((cap) => {
              const Icon = cap.icon;
              return (
                <div
                  key={cap.code}
                  className="bg-chalk border border-obsidian/15 p-6 flex flex-col justify-between gap-4"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <Icon className="w-5 h-5 text-obsidian" />
                      <span className="font-mono text-[10px] tracking-[0.14em] text-graphite">
                        {cap.code}
                      </span>
                    </div>
                    <h3 className="font-display text-lg font-semibold">{cap.title}</h3>
                    <p className="text-sm text-obsidian/75 leading-relaxed">{cap.desc}</p>
                  </div>
                </div>
              );
            })}

            {/* Why URL X-RAY tile */}
            <div className="bg-obsidian text-cool-silver border border-obsidian p-6 flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-phosphor-lime">
                  WHY URL X-RAY?
                </span>
                <h3 className="font-display text-lg font-semibold">
                  Evidence first. Never an unexplained black-box verdict.
                </h3>
                <p className="text-sm text-cool-silver/75 leading-relaxed">
                  URL X-RAY does not rely on opaque AI guesses. Every risk classification traces
                  back to deterministic scoring rules, external telemetry, and explicit
                  documentation of what could—and could not—be observed.
                </p>
              </div>
              <Link
                href="/about"
                className="inline-flex items-center gap-1.5 font-mono text-xs uppercase tracking-[0.12em] text-phosphor-lime hover:underline"
              >
                <span>Read Security Methodology</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Educational Awareness: HTTPS Doesn't Mean Trust */}
      <section className="bg-chalk text-obsidian border-b border-obsidian/15 py-14 lg:py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="border border-obsidian bg-obsidian text-cool-silver p-6 sm:p-8 lg:p-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-8 space-y-3">
              <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.16em] text-phosphor-lime">
                <LockOpen className="w-4 h-4" />
                <span>Educational Awareness</span>
              </div>
              <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-[-0.02em]">
                HTTPS DOESN&apos;T MEAN TRUST.
              </h2>
              <p className="text-sm sm:text-base text-cool-silver/80 leading-relaxed max-w-2xl">
                A padlock icon only confirms that traffic between your browser and that server is
                encrypted in transit. Phishing portals routinely obtain valid TLS certificates in
                minutes. Encryption protects the channel—not the honesty of the destination.
              </p>
            </div>
            <div className="lg:col-span-4 flex lg:justify-end">
              <Link
                href="/learn"
                className="inline-flex items-center gap-2 px-5 py-3 bg-phosphor-lime text-obsidian font-mono text-xs font-semibold uppercase tracking-[0.14em] hover:bg-phosphor-lime/90 transition-colors"
              >
                <span>Explore 12 Security Modules</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
