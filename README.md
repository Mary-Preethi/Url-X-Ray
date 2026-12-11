# URL X-RAY

**See Beyond the Link.** *Nothing hides in plain sight.*

URL X-RAY is a URL investigation and redirect intelligence platform that exposes the hidden behavior of web links and translates technical evidence into clear security intelligence.

> **Current Status**: **Phase 1 — Foundation & Visual Identity** is complete. Core server-side investigation modules, pinned-IP redirect tracing, RDAP/DNS/TLS intelligence, threat intelligence, risk scoring, Gemini integration, and PostgreSQL migrations are scheduled across Phases 2–8.

## Repository Structure

- `frontend/` — Next.js App Router + TypeScript + Tailwind CSS + Framer Motion (Optical Forensics design system)
- `backend/` — FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic + PostgreSQL-backed durable worker (`app/workers/scan_worker.py`)
- `docs/` — [Architecture](docs/architecture.md), [Security Model](docs/security-model.md), and [Scoring Methodology](docs/scoring-methodology.md)
- `docker-compose.yml` — Isolated `postgres`, `api`, `worker`, and `frontend` services
- `.env.example` — Environment configuration template (placeholder values only)

## Local Quickstart (Phase 1)

### Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm test
npm run dev
```
