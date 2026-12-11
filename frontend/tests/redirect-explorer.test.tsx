import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RedirectChainExplorer } from "@/components/redirect/RedirectChainExplorer";
import { ToastProvider } from "@/components/shared/ToastProvider";
import type { RedirectChainResponse } from "@/types/scan";

const SAMPLE_CHAIN: RedirectChainResponse = {
  scan_id: "scan-123",
  total_hops: 2,
  redirect_count: 1,
  final_destination: "https://destination.example/landing",
  summary_message: "Resolved after 1 HTTP redirect hop(s).",
  server_side_only_notice:
    "Only server-side HTTP redirects were inspected. JavaScript, meta-refresh tags, and browser-rendered navigation are not executed.",
  hops: [
    {
      hop_number: 1,
      url: "https://bit.ly/demo",
      hostname: "bit.ly",
      http_status: 302,
      location_header: "https://destination.example/landing",
      redirect_type: "302 Found",
      resolution_status: "REDIRECTED",
      resolved_ip: "67.199.248.10",
      ip_version: 4,
      latency_ms: 42,
      timestamp: "2026-12-11T04:00:00Z",
    },
    {
      hop_number: 2,
      url: "https://destination.example/landing",
      hostname: "destination.example",
      http_status: 200,
      resolution_status: "FINAL_DESTINATION",
      resolved_ip: "93.184.216.34",
      ip_version: 4,
      latency_ms: 55,
      timestamp: "2026-12-11T04:00:01Z",
    },
  ],
};

describe("RedirectChainExplorer", () => {
  it("renders redirect hops and allows expanding technical node details", () => {
    render(
      <ToastProvider>
        <RedirectChainExplorer chain={SAMPLE_CHAIN} />
      </ToastProvider>
    );

    expect(screen.getByText("REDIRECT CHAIN EXPLORER")).toBeInTheDocument();
    expect(screen.getByText("bit.ly")).toBeInTheDocument();
    expect(screen.getByText("destination.example")).toBeInTheDocument();
    expect(screen.getByText("67.199.248.10 (IPv4)")).toBeInTheDocument();

    // Expand hop 2
    fireEvent.click(screen.getByRole("button", { name: /Toggle details for hop 2/i }));
    expect(screen.getByText("93.184.216.34 (IPv4)")).toBeInTheDocument();
  });

  it("copies redacted URL when copy button is clicked", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    render(
      <ToastProvider>
        <RedirectChainExplorer chain={SAMPLE_CHAIN} />
      </ToastProvider>
    );

    fireEvent.click(screen.getByRole("button", { name: /Copy URL for hop 1/i }));
    expect(writeText).toHaveBeenCalledWith("https://bit.ly/demo");
  });
});
