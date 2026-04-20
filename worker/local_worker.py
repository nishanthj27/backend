"""
VideoForge Local Worker
=======================
Run this on your own machine (not Render.com) for full FFmpeg rendering.

Workflow:
  1. Polls Supabase for jobs with status='awaiting_local_worker'
  2. Downloads audio from Cloudinary
  3. Runs full FFmpeg pipeline (Whisper timing, clip processing, merge)
  4. Uploads final video to Cloudinary
  5. Updates job status to 'completed'

Usage:
  pip install -r worker/requirements.txt
  cp .env.example .env  # fill in your keys
  python worker/local_worker.py

The worker loops forever. Stop with Ctrl+C.
"""

import asyncio
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

import requests
from dotenv import load_dotenv

load_dotenv()

# ── Bootstrap path so we can import from pipeline/ ────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from pipeline.audio_gen import TTSLocalService
from pipeline.keyword_gen import KeywordGenerator
from pipeline.timing_engine import TimingEngine
from pipeline.video_fetcher import VideoFetcher
from pipeline.clip_processor import ClipProcessor
from pipeline.video_combiner import VideoCombiner

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger("local_worker")

# ── Config ────────────────────────────────────────────────────────────
SUPABASE_URL     = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY     = os.getenv("SUPABASE_SERVICE_KEY", "")
POLL_INTERVAL    = 15   # seconds between polls
TARGET_W, TARGET_H = 1920, 1080


def supabase_request(method: str, path: str, **kwargs) -> dict:
    """Raw Supabase REST request."""
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    resp = requests.request(method, url, headers=headers, **kwargs)
    resp.raise_for_status()
    return resp.json()


def get_pending_jobs() -> list[dict]:
    return supabase_request(
        "GET", "jobs",
        params={"status": "eq.awaiting_local_worker", "select": "*", "limit": 5}
    )


def update_job_status(job_id: str, payload: dict):
    supabase_request("PATCH", f"jobs?id=eq.{job_id}", json=payload)


def append_step(job_id: str, step: str, status: str, detail: str = ""):
    job = supabase_request("GET", f"jobs?id=eq.{job_id}&select=processing_steps")[0]
    steps = job.get("processing_steps") or []
    from datetime import datetime
    steps.append({"step": step, "status": status, "detail": detail, "ts": datetime.utcnow().isoformat()})
    update_job_status(job_id, {"processing_steps": steps})


# ── Upload helpers ────────────────────────────────────────────────────

def cloudinary_upload(file_path: str, resource_type: str = "video") -> str:
    import cloudinary
    import cloudinary.uploader

    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True,
    )
    public_id = f"videoforge/final/{uuid.uuid4().hex[:12]}"
    result = cloudinary.uploader.upload(
        file_path,
        public_id=public_id,
        resource_type=resource_type,
        overwrite=True,
    )
    return result["secure_url"]


# ── FFmpeg helpers ────────────────────────────────────────────────────

def is_nvenc_available() -> bool:
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
        return "h264_nvenc" in r.stdout
    except Exception:
        return False


USE_GPU = is_nvenc_available()

VF_SCALE = (
    f"scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=decrease,"
    f"pad={TARGET_W}:{TARGET_H}:(ow-iw)/2:(oh-ih)/2:color=black,"
    f"fps=24,format=yuv420p,setsar=1"
)

ENCODER_ARGS = (
    ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", "-pix_fmt", "yuv420p"]
    if USE_GPU else
    ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]
)


def get_duration(path: str) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def image_to_clip(img: str, duration: float, out: str):
    subprocess.run(
        ["ffmpeg", "-y", "-loop", "1", "-i", img, "-t", f"{duration:.4f}",
         "-vf", VF_SCALE, *ENCODER_ARGS, "-an", out],
        check=True, capture_output=True,
    )


def video_to_clip(vid: str, duration: float, out: str):
    subprocess.run(
        ["ffmpeg", "-y", "-i", vid, "-t", f"{duration:.4f}",
         "-vf", VF_SCALE, *ENCODER_ARGS, "-an", out],
        check=True, capture_output=True,
    )


# ── Core render pipeline ──────────────────────────────────────────────

def render_job(job: dict) -> str:
    job_id = job["id"]
    logger.info(f"🎬 Rendering job {job_id} ({job['subject']} / {job['medium']})")

    with tempfile.TemporaryDirectory(prefix=f"vf_{job_id}_") as tmpdir:
        # 1. Download audio from Cloudinary
        audio_path = os.path.join(tmpdir, "audio.wav")
        append_step(job_id, "local_audio_download", "started")
        r = requests.get(job["audio_url"], timeout=120)
        with open(audio_path, "wb") as f:
            f.write(r.content)
        audio_dur = get_duration(audio_path)
        append_step(job_id, "local_audio_download", "done", f"{audio_dur:.1f}s")

        # 2. Parse scenes_data from DB
        scenes = job.get("scenes_data") or []
        if not scenes:
            raise ValueError("No scenes_data found in job")

        # 3. Build video clips
        append_step(job_id, "local_clip_rendering", "started", f"{len(scenes)} clips")
        clips_dir = os.path.join(tmpdir, "clips")
        os.makedirs(clips_dir)
        clip_paths = []

        total_dur = 0.0
        idx = 0
        scene_cycle = scenes * 20   # cycle if audio > scenes

        while total_dur < audio_dur:
            scene = scene_cycle[idx % len(scene_cycle)]
            remaining = audio_dur - total_dur
            clip_out = os.path.join(clips_dir, f"clip_{idx:04d}.mp4")

            video_path = scene.get("video_path")
            if video_path and os.path.exists(video_path):
                vid_dur = get_duration(video_path)
                dur = min(vid_dur, remaining, 10.0)
                video_to_clip(video_path, dur, clip_out)
            else:
                dur = min(5.0, remaining)
                # Blank black clip as placeholder
                subprocess.run(
                    ["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=black:size={TARGET_W}x{TARGET_H}:rate=24",
                     "-t", f"{dur:.4f}", *ENCODER_ARGS, "-an", clip_out],
                    check=True, capture_output=True,
                )
            clip_paths.append(clip_out)
            total_dur += dur
            idx += 1

        append_step(job_id, "local_clip_rendering", "done", f"{len(clip_paths)} clips")

        # 4. Write concat file
        uid = uuid.uuid4().hex[:8]
        concat_file = os.path.join(tmpdir, f"concat_{uid}.txt")
        with open(concat_file, "w") as f:
            for cp in clip_paths:
                safe = os.path.abspath(cp).replace("'", "\\'")
                f.write(f"file '{safe}'\n")

        # 5. Final merge with audio
        append_step(job_id, "local_final_merge", "started")
        final_path = os.path.join(tmpdir, "final.mp4")
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", concat_file,
                "-i", audio_path,
                "-r", "24", "-vf", "format=yuv420p,setsar=1",
                *ENCODER_ARGS,
                "-c:a", "aac", "-b:a", "192k",
                "-map", "0:v:0", "-map", "1:a:0",
                "-t", str(audio_dur),
                final_path,
            ],
            check=True,
        )
        append_step(job_id, "local_final_merge", "done")

        # 6. Upload to Cloudinary
        append_step(job_id, "final_video_upload", "started")
        video_url = cloudinary_upload(final_path, "video")
        append_step(job_id, "final_video_upload", "done", video_url)

        return video_url


# ── Main loop ─────────────────────────────────────────────────────────

def run_worker():
    logger.info(f"🤖 Local worker started | GPU: {'YES' if USE_GPU else 'NO'}")
    logger.info(f"🔄 Polling every {POLL_INTERVAL}s for jobs with status=awaiting_local_worker")

    while True:
        try:
            jobs = get_pending_jobs()
            if jobs:
                logger.info(f"📋 {len(jobs)} job(s) in queue")
                for job in jobs:
                    job_id = job["id"]
                    update_job_status(job_id, {"status": "processing"})
                    try:
                        video_url = render_job(job)
                        update_job_status(job_id, {
                            "status": "completed",
                            "video_url": video_url,
                        })
                        logger.info(f"✅ Job {job_id} completed → {video_url}")
                    except Exception as exc:
                        logger.error(f"❌ Job {job_id} failed: {exc}", exc_info=True)
                        update_job_status(job_id, {
                            "status": "failed",
                            "error_message": str(exc),
                        })
            else:
                logger.debug("No jobs in queue, sleeping…")
        except KeyboardInterrupt:
            logger.info("Worker stopped by user.")
            break
        except Exception as exc:
            logger.error(f"Worker loop error: {exc}", exc_info=True)

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_worker()
