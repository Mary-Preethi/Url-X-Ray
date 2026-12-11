import React from "react";
import Link from "next/link";
import { ArrowRight, BookOpen } from "lucide-react";
import { SiteNav } from "@/components/shared/SiteNav";
import { SiteFooter } from "@/components/shared/SiteFooter";

const PLANNED_MODULES = [
  "01. What is a URL?",
  "02. What happens when you click a link?",
  "03. What is a URL shortener?",
  "04. How do HTTP redirects work?",
  "05. What is DNS?",
  "06. What is domain age?",
  "07. What is phishing?",
  "08. What is domain spoofing?",
  "09. What is HTTPS?",
  "10. Why does HTTPS not guarantee safety?",
  "11. What is threat intelligence?",
  "12. What is Server-Side Request Forgery?",
];

export default function LearnPage() {
  return (
    <div className="min-h-screen flex flex-col bg-chalk text-obsidian">
      <SiteNav mode="light" />
      <main className="flex-1 optical-grid-light py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
          <div className="space-y-3 max-w-2xl">
            <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.16em] text-graphite">
              <BookOpen className="w-3.5 h-3.5 text-obsidian" />
              <span>Educational Curriculum · Phase 7 Expansion</span>
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em]">
              LEARN WEB &amp; URL SECURITY
            </h1>
            <p className="text-sm sm:text-base text-obsidian/80 leading-relaxed">
              Interactive diagrams and plain-language security modules for each of the 12 core URL
              forensics topics are scheduled for Phase 7. Below is the curriculum index.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {PLANNED_MODULES.map((title) => (
              <div
                key={title}
                className="bg-chalk border border-obsidian/15 p-4 font-mono text-xs text-obsidian flex items-center justify-between"
              >
                <span>{title}</span>
                <span className="text-[10px] text-graphite uppercase">Phase 7</span>
              </div>
            ))}
          </div>

          <Link
            href="/scan"
            className="inline-flex items-center gap-2 px-5 py-3 bg-obsidian text-chalk font-mono text-xs uppercase tracking-[0.14em]"
          >
            <span>Open Investigation Workspace</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
