# URL X-RAY — System Architecture

## Overview

URL X-RAY is a URL investigation and redirect intelligence platform built around three isolated tiers:

1. **Frontend (`frontend/`)**: Next.js (App Router, TypeScript, Tailwind CSS, Framer Motion) implementing the **Optical Forensics** dual-environment UI (Chalk `#F4F5F2` for public exploration; Obsidian `#111416` for active investigation).
2. **Control & Query API (`backend/app/main.py`)**: FastAPI service exposing versioned REST endpoints (`/api/scans/*`), enforcing strict CORS, security headers, rate limiting, and input validation.
3. **Durable Scanner Worker (`backend/app/workers/scan_worker.py`)**: Dedicated background worker backed by a PostgreSQL `scan_jobs` queue (`SELECT ... FOR UPDATE SKIP LOCKED`, worker leases, heartbeats, and crash/restart recovery).

```mermaid
flowchart LR
    U["Browser"] -->|"HTTP/HTTPS"| FE["Next.js Frontend"]
    FE -->|"REST JSON"| API["FastAPI API"]
    API -->|"Persist Scan + Enqueue Job"| PG[("PostgreSQL 16")]
    WRK["Durable Scan Worker"] -->|"Claim Lease / Update 8 Stages"| PG
    WRK -->|"Pinned-IP Transport (A/AAAA Public Only)"| EXT["Target Servers"]
    WRK -->|"RDAP / DNS / SNI TLS"| INFRA["Public DNS & RDAP"]
    WRK -->|"HTTPS (Server Key)"| GSB["Google Safe Browsing"]
    WRK -->|"Redacted Evidence Only"| GEM["Google Gemini"]
```

## Durable Background Job Execution

URL investigations never rely on untracked in-process `FastAPI BackgroundTasks`. Instead:

- `POST /api/scans` atomically inserts a `scans` record and a `scan_jobs` row in a single PostgreSQL transaction.
- Worker instances poll and claim pending jobs using `SELECT ... FOR UPDATE SKIP LOCKED`.
- Active jobs carry a lease (`locked_by`, `locked_at`, `lease_expires_at`) refreshed at stage boundaries.
- If a worker restarts or crashes mid-scan, expired leases are automatically reclaimed and retried up to `WORKER_MAX_ATTEMPTS`.
- Each of the 8 investigation stages writes its exact state into `scans.stages_state`, ensuring the frontend always observes true backend progress across process restarts.
