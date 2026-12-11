import type {
  RedirectChainResponse,
  ScanListResponse,
  ScanSummary,
} from "@/types/scan";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function parseErrorMessage(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (typeof data?.message === "string") return data.message;
  } catch {
    // ignore non-json
  }
  return `Request failed with HTTP ${res.status}.`;
}

export async function createScan(url: string): Promise<ScanSummary> {
  const res = await fetch(`${API_BASE}/api/scans`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) {
    throw new Error(await parseErrorMessage(res));
  }
  return res.json();
}

export async function getScan(scanId: string): Promise<ScanSummary> {
  const res = await fetch(`${API_BASE}/api/scans/${encodeURIComponent(scanId)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorMessage(res));
  }
  return res.json();
}

export async function listScans(limit = 12): Promise<ScanListResponse> {
  const res = await fetch(`${API_BASE}/api/scans?limit=${limit}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await parseErrorMessage(res));
  }
  return res.json();
}

export async function getScanRedirects(scanId: string): Promise<RedirectChainResponse> {
  const res = await fetch(
    `${API_BASE}/api/scans/${encodeURIComponent(scanId)}/redirects`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error(await parseErrorMessage(res));
  }
  return res.json();
}

export async function deleteScan(scanId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/scans/${encodeURIComponent(scanId)}`, {
    method: "DELETE",
  });
  if (!res.ok && res.status !== 204) {
    throw new Error(await parseErrorMessage(res));
  }
}
