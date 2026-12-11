from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.scans import router as scans_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import init_db_schema
from app.schemas.scan import HealthResponse

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("urlxray.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("URL X-RAY API starting in %s mode", settings.app_env)
    if settings.database_url.startswith("sqlite"):
        await init_db_schema()
    yield
    logger.info("URL X-RAY API shutting down")


app = FastAPI(
    title="URL X-RAY Investigation API",
    version="0.2.0",
    description="Controlled server-side URL investigation and redirect intelligence platform.",
    docs_url="/api/docs" if settings.app_env != "production" else None,
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(Exception)
async def safe_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled API exception: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred while processing the request.",
        },
    )


app.include_router(scans_router)


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        scanner_enabled=settings.scanner_enabled,
        integrations={
            "google_safe_browsing": bool(settings.google_safe_browsing_api_key.strip()),
            "gemini_ai": bool(settings.gemini_api_key.strip()),
        },
    )
