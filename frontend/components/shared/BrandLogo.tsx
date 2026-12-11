import React from "react";

interface BrandLogoProps {
  mode?: "light" | "dark";
  compact?: boolean;
}

export function BrandLogo({ mode = "light", compact = false }: BrandLogoProps) {
  const strokeColor = mode === "dark" ? "#E5E8E7" : "#111416";
  const subColor = mode === "dark" ? "text-graphite" : "text-graphite";
  const textColor = mode === "dark" ? "text-cool-silver" : "text-obsidian";

  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <svg
        width="28"
        height="28"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect
          x="1.5"
          y="1.5"
          width="25"
          height="25"
          rx="2"
          stroke={strokeColor}
          strokeWidth="1.25"
          strokeOpacity="0.35"
        />
        <circle
          cx="14"
          cy="14"
          r="7.5"
          stroke={strokeColor}
          strokeWidth="1.35"
        />
        <path
          d="M14 2.5V6M14 22V25.5M2.5 14H6M22 14H25.5"
          stroke={strokeColor}
          strokeWidth="1.25"
        />
        <circle cx="14" cy="14" r="2.2" fill="#C7F05A" />
      </svg>
      <span className="flex flex-col leading-none">
        <span className={`font-display text-sm font-bold tracking-[0.14em] ${textColor}`}>
          URL X-RAY
        </span>
        {!compact && (
          <span className={`font-mono text-[9px] tracking-[0.18em] uppercase mt-0.5 ${subColor}`}>
            OPTICAL FORENSICS
          </span>
        )}
      </span>
    </span>
  );
}
