"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight, Menu, X } from "lucide-react";
import { BrandLogo } from "./BrandLogo";

interface SiteNavProps {
  mode?: "light" | "dark";
}

const NAV_LINKS = [
  { label: "Home", href: "/" },
  { label: "How It Works", href: "/#how-it-works" },
  { label: "Learn", href: "/learn" },
  { label: "About", href: "/about" },
];

export function SiteNav({ mode = "light" }: SiteNavProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();

  const isDark = mode === "dark";
  const headerClass = isDark
    ? "bg-obsidian/95 text-cool-silver border-b border-cool-silver/15"
    : "bg-chalk/95 text-obsidian border-b border-obsidian/15";

  return (
    <header className={`sticky top-0 z-40 backdrop-blur-sm ${headerClass}`}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link href="/" aria-label="URL X-RAY Home">
          <BrandLogo mode={mode} compact={isDark} />
        </Link>

        <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-7">
          {NAV_LINKS.map((item) => {
            const active = item.href === pathname;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`text-xs font-mono uppercase tracking-[0.14em] transition-colors ${
                  active
                    ? isDark
                      ? "text-phosphor-lime"
                      : "text-obsidian font-semibold underline decoration-phosphor-lime decoration-2 underline-offset-4"
                    : isDark
                      ? "text-cool-silver/75 hover:text-cool-silver"
                      : "text-graphite hover:text-obsidian"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden md:flex items-center gap-3">
          <Link
            href="/scan"
            className={`inline-flex items-center gap-1.5 px-4 py-2 text-xs font-mono font-medium uppercase tracking-[0.12em] border transition-colors ${
              isDark
                ? "bg-phosphor-lime text-obsidian border-phosphor-lime hover:bg-phosphor-lime/90"
                : "bg-obsidian text-chalk border-obsidian hover:bg-obsidian/90"
            }`}
          >
            <span>Launch Scanner</span>
            <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <button
          type="button"
          className={`md:hidden p-2 border ${
            isDark ? "border-cool-silver/20 text-cool-silver" : "border-obsidian/20 text-obsidian"
          }`}
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div
          className={`md:hidden border-t px-4 py-4 space-y-3 ${
            isDark
              ? "bg-obsidian border-cool-silver/15 text-cool-silver"
              : "bg-chalk border-obsidian/15 text-obsidian"
          }`}
        >
          <div className="flex flex-col gap-2">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="py-2 text-xs font-mono uppercase tracking-[0.14em] border-b border-current/10"
              >
                {item.label}
              </Link>
            ))}
          </div>
          <Link
            href="/scan"
            onClick={() => setMobileOpen(false)}
            className={`w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-xs font-mono font-medium uppercase tracking-[0.12em] ${
              isDark ? "bg-phosphor-lime text-obsidian" : "bg-obsidian text-chalk"
            }`}
          >
            <span>Launch Scanner</span>
            <ArrowUpRight className="w-4 h-4" />
          </Link>
        </div>
      )}
    </header>
  );
}
