import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { validateAndRedactUrlInput } from "@/lib/url-privacy";
import LandingPage from "@/app/page";
import { ToastProvider } from "@/components/shared/ToastProvider";
import { ScanDraftProvider } from "@/components/shared/ScanDraftContext";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/",
}));

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <ToastProvider>
      <ScanDraftProvider>{ui}</ScanDraftProvider>
    </ToastProvider>
  );
}

describe("URL validation and privacy redaction", () => {
  it("rejects empty and unsupported schemes", () => {
    expect(validateAndRedactUrlInput("").valid).toBe(false);
    expect(validateAndRedactUrlInput("javascript:alert(1)").valid).toBe(false);
    expect(validateAndRedactUrlInput("file:///etc/passwd").valid).toBe(false);
    expect(validateAndRedactUrlInput("ftp://example.com").valid).toBe(false);
  });

  it("rejects embedded credentials", () => {
    const res = validateAndRedactUrlInput("https://admin:secret@example.com/login");
    expect(res.valid).toBe(false);
    expect(res.error).toMatch(/credentials/i);
  });

  it("masks sensitive query parameters", () => {
    const res = validateAndRedactUrlInput(
      "https://example.com/reset?token=topsecret123&sig=abc&page=2"
    );
    expect(res.valid).toBe(true);
    expect(res.redactedDisplay).not.toContain("topsecret123");
    expect(res.redactedDisplay).not.toContain("sig=abc");
    expect(res.redactedDisplay).toContain("page=2");
    expect(res.redactedParams).toEqual(["token", "sig"]);
  });
});

describe("Landing page rendering", () => {
  it("renders key brand statements and interactive input", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText("THE LINK IS ONLY THE SURFACE.")).toBeInTheDocument();
    expect(screen.getByText("ONE LINK. MULTIPLE LAYERS.")).toBeInTheDocument();
    expect(screen.getByText("HTTPS DOESN'T MEAN TRUST.")).toBeInTheDocument();

    const input = screen.getByPlaceholderText("Paste a URL to investigate...");
    fireEvent.change(input, { target: { value: "ftp://invalid.example" } });
    fireEvent.click(screen.getByRole("button", { name: /INSPECT A LINK/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/Unsupported scheme/i);
  });
});
