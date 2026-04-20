"""
VideoForge API — AI-powered YouTube video generation SaaS
FastAPI backend with async processing, Celery queues, and Supabase
"""

import time
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.api.routes import auth, jobs, videos

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 VideoForge API starting up...")
    yield
    logger.info("🛑 VideoForge API shutting down...")


app = FastAPI(
    title="VideoForge API",
    description="AI-powered YouTube video generation SaaS — script → audio → video, fully automated",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ── CORS ──────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request timing middleware ──────────────────────────────────────────
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}s"
    return response


# ── Global exception handler ──────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": type(exc).__name__},
    )


# ── Routes ────────────────────────────────────────────────────────────
app.include_router(auth.router,   prefix="/api/v1/auth",   tags=["auth"])
app.include_router(jobs.router,   prefix="/api/v1/jobs",   tags=["jobs"])
app.include_router(videos.router, prefix="/api/v1/videos", tags=["videos"])


@app.get("/", tags=["system"])
async def root():
    return {
        "name": "VideoForge API",
        "status": "ok",
        "docs": "/api/docs",
        "health": "/health",
    }


@app.get("/favicon.ico", include_in_schema=False, status_code=204)
async def favicon():
    return None


@app.get("/health", tags=["system"])
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": "VideoForge API",
    }


@app.get("/api/v1/info", tags=["system"])
async def api_info():
    return {
        "name": "VideoForge",
        "description": "AI-powered video generation pipeline",
        "modes": ["cloud", "local_worker"],
        "queue": "Celery + Upstash Redis",
        "storage": "Cloudinary",
        "ai": "Groq (LLaMA 3.1)",
        "tts": "Gemini TTS",
    }
