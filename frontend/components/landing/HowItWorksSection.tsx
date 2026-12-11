import React from "react";

const STAGES = [
  {
    num: "01",
    title: "SUBMIT",
    subtitle: "Paste an unfamiliar URL.",
    detail:
      "Syntax validation, scheme enforcement (HTTP/HTTPS only), and sensitive query-parameter redaction run before any network probe.",
    diagram: (
      <svg viewBox="0 0 120 56" className="w-full h-14" aria-hidden="true">
        <rect x="6" y="14" width="84" height="28" fill="none" stroke="currentColor" strokeOpacity="0.35" />
        <line x1="14" y1="28" x2="68" y2="28" stroke="currentColor" strokeWidth="1.5" />
        <circle cx="104" cy="28" r="8" fill="#C7F05A" />
      </svg>
    ),
  },
  {
    num: "02",
    title: "UNWRAP",
    subtitle: "Reveal its redirect journey.",
    detail:
      "Our pinned-IP HTTP engine inspects hops manually up to 10 redirects without opening the page or executing scripts.",
    diagram: (
      <svg viewBox="0 0 120 56" className="w-full h-14" aria-hidden="true">
        <circle cx="18" cy="28" r="7" fill="none" stroke="currentColor" strokeWidth="1.4" />
        <line x1="25" y1="28" x2="49" y2="28" stroke="#C7F05A" strokeWidth="1.5" />
        <circle cx="58" cy="28" r="7" fill="none" stroke="currentColor" strokeWidth="1.4" />
        <line x1="65" y1="28" x2="89" y2="28" stroke="#C7F05A" strokeWidth="1.5" />
        <rect x="92" y="21" width="14" height="14" fill="#111416" stroke="#C7F05A" strokeWidth="1.4" />
      </svg>
    ),
  },
  {
    num: "03",
    title: "INVESTIGATE",
    subtitle: "Examine domain, reputation and URL signals.",
    detail:
      "RDAP registration age, DNS records, TLS certificate metadata, threat-intelligence status, and URL structure patterns are collected independently.",
    diagram: (
      <svg viewBox="0 0 120 56" className="w-full h-14" aria-hidden="true">
        <rect x="8" y="8" width="44" height="16" fill="none" stroke="currentColor" strokeOpacity="0.4" />
        <rect x="8" y="32" width="44" height="16" fill="none" stroke="currentColor" strokeOpacity="0.4" />
        <rect x="64" y="8" width="48" height="40" fill="none" stroke="#C7F05A" strokeWidth="1.4" />
        <line x1="72" y1="22" x2="104" y2="22" stroke="currentColor" strokeWidth="1.2" />
        <line x1="72" y1="34" x2="96" y2="34" stroke="currentColor" strokeOpacity="0.5" strokeWidth="1.2" />
      </svg>
    ),
  },
  {
    num: "04",
    title: "UNDERSTAND",
    subtitle: "Receive an evidence-based explanation.",
    detail:
      "Deterministic risk scoring separates observed findings from missing intelligence, paired with transparent human-readable guidance.",
    diagram: (
      <svg viewBox="0 0 120 56" className="w-full h-14" aria-hidden="true">
        <line x1="10" y1="44" x2="110" y2="44" stroke="currentColor" strokeOpacity="0.3" />
        <rect x="16" y="26" width="16" height="18" fill="currentColor" fillOpacity="0.25" />
        <rect x="42" y="18" width="16" height="26" fill="currentColor" fillOpacity="0.55" />
        <rect x="68" y="10" width="16" height="34" fill="#C7F05A" />
        <circle cx="100" cy="20" r="6" fill="none" stroke="currentColor" strokeWidth="1.4" />
      </svg>
    ),
  },
];

export function HowItWorksSection() {
  return (
    <section
      id="how-it-works"
      className="bg-chalk text-obsidian border-b border-obsidian/15 py-16 lg:py-20"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        <div className="space-y-2 max-w-2xl">
          <div className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
            Controlled Investigation Pipeline
          </div>
          <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em]">
            HOW IT WORKS
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 border border-obsidian/15 divide-y sm:divide-y-0 sm:divide-x divide-obsidian/15 bg-chalk">
          {STAGES.map((stage) => (
            <div key={stage.num} className="p-6 flex flex-col justify-between gap-5">
              <div className="space-y-3">
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="text-graphite">{stage.num}</span>
                  <span className="px-2 py-0.5 bg-obsidian text-phosphor-lime text-[10px] tracking-[0.14em]">
                    {stage.title}
                  </span>
                </div>
                <div className="text-obsidian py-2 border-y border-obsidian/10">
                  {stage.diagram}
                </div>
                <h3 className="font-display text-lg font-semibold leading-snug">
                  {stage.subtitle}
                </h3>
                <p className="text-xs sm:text-sm text-obsidian/75 leading-relaxed">
                  {stage.detail}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
