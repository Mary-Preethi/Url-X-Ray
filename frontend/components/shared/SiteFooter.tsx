import React from "react";
import Link from "next/link";
import { BrandLogo } from "./BrandLogo";

export function SiteFooter() {
  return (
    <footer className="bg-obsidian text-cool-silver border-t border-cool-silver/15">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 pb-10 border-b border-cool-silver/15">
          <div className="md:col-span-5 space-y-4">
            <BrandLogo mode="dark" />
            <p className="text-sm text-cool-silver/75 max-w-md leading-relaxed">
              URL X-RAY is an explainable URL investigation and redirect intelligence platform.
              Inspections execute server-side without opening destinations in your browser.
            </p>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-graphite">
              Nothing hides in plain sight.
            </p>
          </div>

          <div className="md:col-span-2 space-y-2.5">
            <h3 className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              Platform
            </h3>
            <ul className="space-y-2 text-xs font-mono text-cool-silver/80">
              <li>
                <Link href="/scan" className="hover:text-phosphor-lime transition-colors">
                  Investigation Workspace
                </Link>
              </li>
              <li>
                <Link href="/#how-it-works" className="hover:text-phosphor-lime transition-colors">
                  How It Works
                </Link>
              </li>
              <li>
                <Link href="/learn" className="hover:text-phosphor-lime transition-colors">
                  Learn Web Security
                </Link>
              </li>
            </ul>
          </div>

          <div className="md:col-span-3 space-y-2.5">
            <h3 className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              Methodology & Trust
            </h3>
            <ul className="space-y-2 text-xs font-mono text-cool-silver/80">
              <li>
                <Link href="/about#methodology" className="hover:text-phosphor-lime transition-colors">
                  Security Methodology
                </Link>
              </li>
              <li>
                <Link href="/about#limitations" className="hover:text-phosphor-lime transition-colors">
                  Limitations & Non-Guarantees
                </Link>
              </li>
              <li>
                <Link href="/about#privacy" className="hover:text-phosphor-lime transition-colors">
                  Privacy & Retention Policy
                </Link>
              </li>
            </ul>
          </div>

          <div className="md:col-span-2 space-y-2.5">
            <h3 className="font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              Contact
            </h3>
            <p className="text-xs font-mono text-cool-silver/75 leading-relaxed">
              Security & research inquiries:
              <br />
              <span className="text-cool-silver">security@urlxray.example</span>
              <span className="block text-[10px] text-graphite mt-1">(Contact placeholder)</span>
            </p>
          </div>
        </div>

        <div className="pt-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-[11px] font-mono text-graphite">
          <p>© {new Date().getFullYear()} URL X-RAY. Independent URL intelligence engineering.</p>
          <p>Server-side HTTP inspection only · No client-side script execution</p>
        </div>
      </div>
    </footer>
  );
}
