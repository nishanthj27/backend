"""
Supabase client wrapper.
Uses the service-role key on the server side to bypass RLS for worker tasks.
All user-facing reads use the anon key + JWT from the frontend.
"""

import logging
from typing import Optional
from supabase import create_client, Client
from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Two clients ───────────────────────────────────────────────────────
# `db`        → service-role key — for background workers / admin ops
# `db_public` → anon key         — for validating user JWTs

_db: Optional[Client] = None
_db_public: Optional[Client] = None


def get_db() -> Client:
    """Service-role Supabase client (server-only)."""
    global _db
    if _db is None:
        _db = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
    return _db


def get_public_db() -> Client:
    """Anon-key Supabase client (for verifying user tokens)."""
    global _db_public
    if _db_public is None:
        _db_public = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    return _db_public


async def init_db():
    """Called at startup to verify Supabase connectivity."""
    try:
        db = get_db()
        db.table("jobs").select("id").limit(1).execute()
        logger.info("✅ Supabase connection OK")
    except Exception as exc:
        logger.warning(f"⚠️  Supabase ping failed (may be cold start): {exc}")


# ── Job helpers ───────────────────────────────────────────────────────

def get_job(job_id: str) -> Optional[dict]:
    db = get_db()
    result = db.table("jobs").select("*").eq("id", job_id).single().execute()
    return result.data


def update_job(job_id: str, payload: dict) -> dict:
    db = get_db()
    result = (
        db.table("jobs")
        .update(payload)
        .eq("id", job_id)
        .execute()
    )
    return result.data


def append_step(job_id: str, step: dict):
    """Append a processing step log entry to the job's steps array."""
    job = get_job(job_id)
    if not job:
        return
    steps = job.get("processing_steps", []) or []
    steps.append(step)
    update_job(job_id, {"processing_steps": steps})


def log_usage(user_id: str, job_id: str, action: str, metadata: dict = {}):
    db = get_db()
    db.table("usage_logs").insert(
        {"user_id": user_id, "job_id": job_id, "action": action, "metadata": metadata}
    ).execute()
