"""
Central configuration using pydantic-settings.
All secrets come from environment variables / .env file.
"""

from functools import lru_cache
from typing import List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────
    APP_NAME: str = "VideoForge"
    APP_ENV: str = "development"          # development | production
    SECRET_KEY: str = "change-me-in-prod-use-openssl-rand-hex-32"
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "https://videoforge.vercel.app",  # update with your Vercel URL
    ]

    # ── Supabase ─────────────────────────────────────────────────────
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""        # server-side only (bypasses RLS)

    # ── Redis (Upstash) ───────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    # For Upstash: rediss://default:<password>@<host>:<port>

    # ── AI — Groq (free tier, fast LLaMA inference) ───────────────────
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.1-8b-instant"   # free & fast

    # ── TTS — Google Gemini ───────────────────────────────────────────
    GOOGLE_API_KEY_1: str = ""
    GOOGLE_API_KEY_2: str = ""
    GOOGLE_API_KEY_3: str = ""
    GEMINI_TTS_MODEL: str = "gemini-2.5-flash-preview-tts"

    # ── Pexels (stock video) ──────────────────────────────────────────
    PEXELS_API_KEY: str = ""

    # ── Cloudinary (media storage, free 25 GB) ────────────────────────
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_UPLOAD_PRESET: str = "videoforge_unsigned"

    # ── Celery / Worker ───────────────────────────────────────────────
    CELERY_RESULT_BACKEND: str = ""       # defaults to REDIS_URL if empty
    TASK_TIMEOUT_SECONDS: int = 3600      # 1 h max per job

    # ── Rate limiting ─────────────────────────────────────────────────
    MAX_JOBS_PER_USER_FREE: int = 5       # free-tier cap
    MAX_JOBS_PER_USER_PRO: int = 100

    @staticmethod
    def _clean_env_value(value: str) -> str:
        cleaned = (value or "").strip()
        if "#" in cleaned:
            cleaned = cleaned.split("#", 1)[0].strip()
        return cleaned

    @staticmethod
    def _normalize_redis_url(url: str) -> str:
        cleaned = Settings._clean_env_value(url)
        if not cleaned:
            return cleaned

        parts = urlsplit(cleaned)
        if parts.scheme != "rediss":
            return cleaned

        params = dict(parse_qsl(parts.query, keep_blank_values=True))
        params.setdefault("ssl_cert_reqs", "CERT_NONE")
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))

    @property
    def redis_url(self) -> str:
        return self._normalize_redis_url(self.REDIS_URL)

    @property
    def celery_backend(self) -> str:
        backend = self._clean_env_value(self.CELERY_RESULT_BACKEND)
        return self._normalize_redis_url(backend or self.REDIS_URL)

    @property
    def google_api_keys(self) -> list[str]:
        keys = [self.GOOGLE_API_KEY_1, self.GOOGLE_API_KEY_2, self.GOOGLE_API_KEY_3]
        return [k for k in keys if k]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
