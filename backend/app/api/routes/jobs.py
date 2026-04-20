"""
Jobs API routes.

POST   /jobs          → create job + enqueue Celery task
GET    /jobs          → list user's jobs
GET    /jobs/{id}     → get single job (incl. processing_steps log)
DELETE /jobs/{id}     → cancel / delete job
POST   /jobs/{id}/retry → re-queue a failed job
"""

import logging
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db, update_job, log_usage
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Request / Response models ─────────────────────────────────────────

class JobCreateRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=100, example="Chemistry")
    medium: str  = Field(..., min_length=1, max_length=50,  example="English")
    custom_script: str | None = Field(
        None,
        description="Optional: supply your own script. If empty, AI generates one.",
    )
    topic_hints: str | None = Field(
        None,
        description="Extra hints for AI script generation (e.g. 'focus on organic chemistry').",
    )
    mode: Literal["cloud", "local_worker"] = Field(
        "cloud",
        description="cloud = Cloudinary transformations; local_worker = FFmpeg on your machine",
    )
    voice_name: str = "Puck"
    language: Literal["Tamil", "English", "Tanglish"] = "Tamil"


class JobResponse(BaseModel):
    id: str
    status: str
    subject: str
    medium: str
    mode: str
    created_at: str
    celery_task_id: str | None = None
    video_url: str | None = None
    audio_url: str | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    seo_tags: list[str] | None = None
    error_message: str | None = None
    processing_steps: list | None = None


# ── Helpers ───────────────────────────────────────────────────────────

def _check_rate_limit(user_id: str):
    db = get_db()
    active = (
        db.table("jobs")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .in_("status", ["pending", "processing"])
        .execute()
    )
    count = active.count or 0
    limit = settings.MAX_JOBS_PER_USER_FREE
    if count >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You already have {count} active job(s). Max {limit} concurrent jobs on free tier.",
        )


# ── Routes ────────────────────────────────────────────────────────────

@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_job(
    payload: JobCreateRequest,
    user: dict = Depends(get_current_user),
):
    """Create a new video generation job and enqueue it."""
    _check_rate_limit(user["id"])

    job_id = str(uuid.uuid4())

    db = get_db()
    db.table("jobs").insert(
        {
            "id": job_id,
            "user_id": user["id"],
            "subject": payload.subject,
            "medium": payload.medium,
            "custom_script": payload.custom_script,
            "topic_hints": payload.topic_hints,
            "mode": payload.mode,
            "voice_name": payload.voice_name,
            "language": payload.language,
            "status": "pending",
            "processing_steps": [],
        }
    ).execute()

    # Enqueue the Celery task
    task = celery_app.send_task(
        "app.workers.tasks.run_pipeline",
        args=[job_id],
        task_id=job_id,
        countdown=0,
    )

    update_job(job_id, {"celery_task_id": task.id})
    log_usage(user["id"], job_id, "job_created", {"subject": payload.subject, "mode": payload.mode})

    logger.info(f"Job {job_id} created and enqueued for user {user['id']}")

    return {
        "job_id": job_id,
        "status": "pending",
        "message": "Job enqueued. Poll /api/v1/jobs/{job_id} for status.",
        "celery_task_id": task.id,
    }


@router.get("")
async def list_jobs(
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
):
    """List all jobs for the current user, newest first."""
    db = get_db()
    offset = (page - 1) * limit
    result = (
        db.table("jobs")
        .select("id,subject,medium,status,mode,created_at,updated_at,seo_title,video_url,audio_url,error_message")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    return {"jobs": result.data, "page": page, "limit": limit}


@router.get("/{job_id}")
async def get_job(
    job_id: str,
    user: dict = Depends(get_current_user),
):
    """Get full job detail including processing_steps log."""
    db = get_db()
    result = (
        db.table("jobs")
        .select("*")
        .eq("id", job_id)
        .eq("user_id", user["id"])
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Job not found")
    return result.data


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: str,
    user: dict = Depends(get_current_user),
):
    """Delete a job record (does not cancel a running worker, just removes DB row)."""
    db = get_db()
    result = (
        db.table("jobs")
        .delete()
        .eq("id", job_id)
        .eq("user_id", user["id"])
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Job not found")


@router.post("/{job_id}/retry")
async def retry_job(
    job_id: str,
    user: dict = Depends(get_current_user),
):
    """Re-queue a failed job."""
    db = get_db()
    result = (
        db.table("jobs")
        .select("*")
        .eq("id", job_id)
        .eq("user_id", user["id"])
        .single()
        .execute()
    )
    job = result.data
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] not in ("failed", "completed"):
        raise HTTPException(status_code=400, detail=f"Cannot retry a job with status '{job['status']}'")

    update_job(job_id, {"status": "pending", "error_message": None, "processing_steps": []})

    task = celery_app.send_task("app.workers.tasks.run_pipeline", args=[job_id])
    update_job(job_id, {"celery_task_id": task.id})

    log_usage(user["id"], job_id, "job_retried", {})
    return {"message": "Job re-queued", "celery_task_id": task.id}
