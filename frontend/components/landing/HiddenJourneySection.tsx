"use client";

import React, { useState } from "react";
import { ArrowDown, ArrowRight, Eye, Layers } from "lucide-react";

const EXAMPLE_CHAIN = [
  {
    step: "SURFACE LINK",
    url: "https://short.example/exam-results",
    host: "short.example",
    detail: "Shortened link shared in a message — destination domain is hidden from the reader.",
    tag: "SHORTENER",
  },
  {
    step: "HOP 01 · HTTP 302",
    url: "https://trk-relay.example/click?camp=edu_notice&ref=[REDACTED]",
    host: "trk-relay.example",
    detail: "Intermediate tracking redirect collects metadata before forwarding the browser.",
    tag: "TRACKING LAYER",
  },
  {
    step: "HOP 02 · HTTP 307",
    url: "https://portal-verify.example-login.invalid/auth",
    host: "portal-verify.example-login.invalid",
    detail: "Cross-domain handoff to an unfamiliar lookalike domain posing as a university portal.",
    tag: "SUSPICIOUS DESTINATION",
  },
];

const LAYER_TYPES = [
  {
    title: "Shortened destinations",
    desc: "Mask the true domain behind familiar shortener aliases.",
  },
  {
    title: "Redirect chains",
    desc: "Route visitors through multiple intermediate servers before landing.",
  },
  {
    title: "Unknown domains",
    desc: "Newly registered or unverified hosts with minimal public history.",
  },
  {
    title: "Tracking parameters",
    desc: "Query strings carrying campaign identifiers or sensitive user tokens.",
  },
  {
    title: "Suspicious destination patterns",
    desc: "Lookalike hostnames, Punycode, excessive subdomains, or obfuscation.",
  },
];

export function HiddenJourneySection() {
  const [unwrapped, setUnwrapped] = useState(true);

  return (
    <section className="bg-cool-silver/45 text-obsidian border-b border-obsidian/15 py-16 lg:py-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <div className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite flex items-center gap-2">
              <Layers className="w-3.5 h-3.5 text-obsidian" />
              <span>The Hidden Journey</span>
            </div>
            <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em]">
              ONE LINK. MULTIPLE LAYERS.
            </h2>
            <p className="text-sm sm:text-base text-obsidian/80 leading-relaxed">
              A student receives a message: <em>&ldquo;Your university examination results have been published. Check here.&rdquo;</em> What looks like one harmless link may pass through several hidden layers before your browser renders a page.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setUnwrapped((prev) => !prev)}
              className="inline-flex items-center gap-2 px-4 py-2 bg-obsidian text-chalk font-mono text-xs uppercase tracking-[0.12em] hover:bg-obsidian/90 transition-colors"
            >
              <Eye className="w-3.5 h-3.5 text-phosphor-lime" />
              <span>{unwrapped ? "Collapse Example Layers" : "Unwrap Example Link"}</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Interactive Example Transformation */}
          <div className="lg:col-span-7 bg-obsidian text-cool-silver border border-obsidian p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-cool-silver/15 pb-3">
              <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-phosphor-lime">
                URL LAYER TRANSFORMATION
              </span>
              <span className="font-mono text-[10px] uppercase tracking-[0.12em] px-2 py-0.5 border border-cool-silver/25 text-cool-silver/80">
                ILLUSTRATIVE EXAMPLE — NOT LIVE SCAN DATA
              </span>
            </div>

            <div className="space-y-3">
              {(unwrapped ? EXAMPLE_CHAIN : [EXAMPLE_CHAIN[0]]).map((node, idx, arr) => (
                <div key={node.step} className="space-y-2">
                  <div
                    className={`p-3.5 border ${
                      idx === 2
                        ? "border-threat-red/60 bg-threat-red/10"
                        : "border-cool-silver/15 bg-obsidian-elevated"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                      <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-graphite">
                        {node.step}
                      </span>
                      <span
                        className={`font-mono text-[10px] uppercase tracking-[0.12em] px-1.5 py-0.5 border ${
                          idx === 2
                            ? "border-threat-red/60 text-threat-red"
                            : "border-phosphor-lime/40 text-phosphor-lime"
                        }`}
                      >
                        {node.tag}
                      </span>
                    </div>
                    <div className="font-mono text-xs sm:text-sm text-cool-silver break-all">
                      {node.url}
                    </div>
                    <p className="text-xs text-cool-silver/70 mt-1.5">{node.detail}</p>
                  </div>
                  {idx < arr.length - 1 && (
                    <div className="flex items-center gap-2 pl-4 text-graphite font-mono text-[10px]">
                      <ArrowDown className="w-3.5 h-3.5 text-phosphor-lime" />
                      <span>Server-side Location header handoff</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* 5 Hidden Layer Categories */}
          <div className="lg:col-span-5 divide-y divide-obsidian/15 border border-obsidian/15 bg-chalk">
            {LAYER_TYPES.map((item, idx) => (
              <div key={item.title} className="p-4 flex items-start gap-3.5">
                <span className="font-mono text-xs text-graphite pt-0.5">
                  0{idx + 1}
                </span>
                <div>
                  <h3 className="font-display text-sm font-semibold text-obsidian flex items-center gap-1.5">
                    <span>{item.title}</span>
                    <ArrowRight className="w-3 h-3 text-graphite" />
                  </h3>
                  <p className="text-xs sm:text-sm text-obsidian/75 mt-1 leading-relaxed">
                    {item.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
