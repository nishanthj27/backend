"""
Celery pipeline tasks.

run_pipeline(job_id)
  └─ step_generate_script   → Groq LLM
  └─ step_generate_audio    → Gemini TTS / edge-tts
  └─ step_extract_keywords  → Groq LLM (batch)
  └─ step_fetch_videos      → Pexels API
  └─ step_upload_assets     → Cloudinary
  └─ step_generate_seo      → Groq LLM
  └─ DONE

For local_worker mode, rendering is handled by the separate local worker process.
"""

import asyncio
import logging
import os
import tempfile
import time
from datetime import datetime

from celery import Task
from celery.utils.log import get_task_logger

from app.workers.celery_app import celery_app
from app.core.database import get_job, update_job, append_step, log_usage
from app.services.ai_service import AIService
from app.services.tts_service import TTSService
from app.services.storage_service import StorageService
from app.services.pexels_service import PexelsService

logger = get_task_logger(__name__)

ai = AIService()
tts = TTSService()
storage = StorageService()
pexels = PexelsService()

CHUNK_SIZE_CHARS = 300  # characters per script chunk for keyword extraction


# ── Helpers ───────────────────────────────────────────────────────────

def _step_log(job_id: str, step: str, status: str, detail: str = ""):
    entry = {
        "step": step,
        "status": status,   # started | done | failed
        "detail": detail,
        "ts": datetime.utcnow().isoformat(),
    }
    append_step(job_id, entry)
    logger.info(f"[{job_id}] {step} → {status} {detail}")


def _split_into_chunks(text: str, max_chars: int = CHUNK_SIZE_CHARS) -> list[str]:
    import re
    sentences = re.split(r"(?<=[.!?।])\s+", text)
    chunks, current = [], ""
    for s in sentences:
        if len(current) + len(s) <= max_chars:
            current += s + " "
        else:
            if current:
                chunks.append(current.strip())
            current = s + " "
    if current:
        chunks.append(current.strip())
    return chunks or [text]


# ── Main pipeline task ────────────────────────────────────────────────

class PipelineTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        job_id = args[0] if args else task_id
        update_job(job_id, {
            "status": "failed",
            "error_message": str(exc),
        })
        logger.error(f"Pipeline FAILED for job {job_id}: {exc}")

    def on_success(self, retval, task_id, args, kwargs):
        job_id = args[0] if args else task_id
        logger.info(f"Pipeline SUCCESS for job {job_id}")


@celery_app.task(
    bind=True,
    base=PipelineTask,
    name="app.workers.tasks.run_pipeline",
    max_retries=2,
    default_retry_delay=60,
    queue="pipeline",
)
def run_pipeline(self, job_id: str):
    """
    Orchestrate all pipeline steps for a job.
    Each step updates the DB with progress so the frontend can poll.
    """
    job = get_job(job_id)
    if not job:
        raise ValueError(f"Job {job_id} not found")

    update_job(job_id, {"status": "processing"})

    try:
        # ── Step 1: Script ────────────────────────────────────────────
        _step_log(job_id, "script_generation", "started")

        if job.get("custom_script"):
            script = job["custom_script"]
            _step_log(job_id, "script_generation", "done", "Used user-provided script")
        else:
            script = asyncio.run(
                ai.generate_script(
                    subject=job["subject"],
                    medium=job["medium"],
                    language=job.get("language", "Tamil"),
                    topic_hints=job.get("topic_hints"),
                )
            )
            _step_log(job_id, "script_generation", "done", f"{len(script.split())} words")

        update_job(job_id, {"generated_script": script})

        # ── Step 2: Audio ─────────────────────────────────────────────
        _step_log(job_id, "audio_generation", "started")

        with tempfile.TemporaryDirectory() as tmpdir:
            audio_path = os.path.join(tmpdir, f"{job_id}.wav")

            asyncio.run(
                tts.generate_audio(
                    text=script,
                    output_path=audio_path,
                    voice_name=job.get("voice_name", "Puck"),
                    language=job.get("language", "Tamil"),
                )
            )
            _step_log(job_id, "audio_generation", "done")

            # ── Step 3: Upload audio ──────────────────────────────────
            _step_log(job_id, "audio_upload", "started")
            audio_url = storage.upload_audio(audio_path, job_id)
            update_job(job_id, {"audio_url": audio_url})
            _step_log(job_id, "audio_upload", "done", audio_url)

        # ── Step 4: Keywords ──────────────────────────────────────────
        _step_log(job_id, "keyword_extraction", "started")
        chunks = _split_into_chunks(script)
        keyword_lists = asyncio.run(ai.batch_keywords(chunks))
        scenes_data = [
            {"text": c, "keywords": kw}
            for c, kw in zip(chunks, keyword_lists)
        ]
        _step_log(job_id, "keyword_extraction", "done", f"{len(chunks)} chunks")

        # ── Step 5: Fetch Pexels videos ───────────────────────────────
        _step_log(job_id, "video_fetch", "started")
        scenes_with_videos = []
        for idx, scene in enumerate(scenes_data):
            video_path = pexels.fetch_for_scene(
                keywords=scene["keywords"],
                scene_text=scene["text"],
                duration=5.0,
                job_id=job_id,
                scene_idx=idx,
            )
            if video_path:
                scene["video_path"] = video_path
                scenes_with_videos.append(scene)

        _step_log(job_id, "video_fetch", "done", f"{len(scenes_with_videos)} clips found")

        # ── Step 6: Upload video clips (cloud mode) ───────────────────
        if job.get("mode") == "cloud":
            _step_log(job_id, "video_upload", "started", "Cloud mode: Cloudinary transforms")
            uploaded_urls = []
            for idx, scene in enumerate(scenes_with_videos[:5]):   # limit to 5 for free tier
                if scene.get("video_path") and os.path.exists(scene["video_path"]):
                    url = storage.upload_video(scene["video_path"], f"{job_id}_clip_{idx}")
                    uploaded_urls.append(url)

            # For cloud mode, we create a Cloudinary playlist URL
            # The actual merge is done client-side or via Cloudinary
            placeholder_video_url = uploaded_urls[0] if uploaded_urls else None
            update_job(job_id, {"video_url": placeholder_video_url})
            _step_log(job_id, "video_upload", "done", f"{len(uploaded_urls)} clips uploaded")

        elif job.get("mode") == "local_worker":
            # Save scenes_data to DB so local worker can pick it up
            update_job(job_id, {
                "scenes_data": scenes_with_videos,
                "status": "awaiting_local_worker",
            })
            _step_log(job_id, "local_worker_handoff", "done",
                      "Job ready for local FFmpeg worker. Run: python local_worker.py")
            return  # Don't mark as completed yet — local worker will do that

        # ── Step 7: SEO ───────────────────────────────────────────────
        _step_log(job_id, "seo_generation", "started")
        seo = asyncio.run(
            ai.generate_seo(
                script=script,
                subject=job["subject"],
            )
        )
        update_job(job_id, {
            "seo_title": seo.get("title"),
            "seo_description": seo.get("description"),
            "seo_tags": seo.get("tags", []),
        })
        _step_log(job_id, "seo_generation", "done")

        # ── Complete ──────────────────────────────────────────────────
        update_job(job_id, {"status": "completed"})
        log_usage(job["user_id"], job_id, "job_completed", {"mode": job.get("mode")})

    except Exception as exc:
        logger.error(f"Pipeline error for {job_id}: {exc}", exc_info=True)
        _step_log(job_id, "pipeline", "failed", str(exc))
        update_job(job_id, {"status": "failed", "error_message": str(exc)})
        raise self.retry(exc=exc, countdown=60)
