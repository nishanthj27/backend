"""Local FFmpeg worker for jobs in `awaiting_local_worker` state.

This implementation is self-contained and does not depend on optional
`worker/pipeline/*` modules.
"""

import logging
import os
import subprocess
import tempfile
import time
import uuid
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger("local_worker")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
POLL_INTERVAL = int(os.getenv("LOCAL_WORKER_POLL_INTERVAL", "15"))
TARGET_W, TARGET_H = 1920, 1080

VF_SCALE = (
    f"scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=decrease,"
    f"pad={TARGET_W}:{TARGET_H}:(ow-iw)/2:(oh-ih)/2:color=black,"
    "fps=24,format=yuv420p,setsar=1"
)


def _ensure_env() -> None:
    missing = [
        key for key, val in {
            "SUPABASE_URL": SUPABASE_URL,
            "SUPABASE_SERVICE_KEY": SUPABASE_KEY,
            "CLOUDINARY_CLOUD_NAME": os.getenv("CLOUDINARY_CLOUD_NAME"),
            "CLOUDINARY_API_KEY": os.getenv("CLOUDINARY_API_KEY"),
            "CLOUDINARY_API_SECRET": os.getenv("CLOUDINARY_API_SECRET"),
        }.items()
        if not (val or "").strip()
    ]
    if missing:
        raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")


def _run(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=capture, text=True)


def _has_command(name: str) -> bool:
    try:
        _run([name, "-version"], capture=True)
        return True
    except Exception:
        return False


def _nvenc_available() -> bool:
    try:
        r = _run(["ffmpeg", "-hide_banner", "-encoders"], capture=True)
        return "h264_nvenc" in r.stdout
    except Exception:
        return False


USE_GPU = _nvenc_available()
ENCODER_ARGS = (
    ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", "-pix_fmt", "yuv420p"]
    if USE_GPU
    else ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]
)


def supabase_request(method: str, path: str, **kwargs):
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    resp = requests.request(method, url, headers=headers, timeout=120, **kwargs)
    if not resp.ok:
        raise RuntimeError(f"Supabase {method} {path} failed: {resp.status_code} {resp.text[:300]}")
    if resp.text:
        return resp.json()
    return []


def get_pending_jobs() -> list[dict]:
    return supabase_request(
        "GET",
        "jobs",
        params={"status": "eq.awaiting_local_worker", "select": "*", "limit": 5},
    )


def update_job_status(job_id: str, payload: dict) -> None:
    supabase_request("PATCH", f"jobs?id=eq.{job_id}", json=payload)


def append_step(job_id: str, step: str, status: str, detail: str = "") -> None:
    job = supabase_request("GET", f"jobs?id=eq.{job_id}&select=processing_steps")[0]
    steps = job.get("processing_steps") or []
    steps.append({"step": step, "status": status, "detail": detail, "ts": datetime.utcnow().isoformat()})
    update_job_status(job_id, {"processing_steps": steps})


def cloudinary_upload(file_path: str) -> str:
    import cloudinary
    import cloudinary.uploader
    from cloudinary.exceptions import BadRequest

    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True,
    )
    public_id = f"videoforge/final/{uuid.uuid4().hex[:12]}"
    upload_kwargs = {
        "public_id": public_id,
        "resource_type": "video",
        "overwrite": True,
    }

    # Some environments leak an invalid preset through global config/env.
    # First try a normal signed upload without preset.
    previous_preset = os.environ.pop("CLOUDINARY_UPLOAD_PRESET", None)
    try:
        result = cloudinary.uploader.upload(file_path, **upload_kwargs)
    except BadRequest as exc:
        if "Upload preset not found" not in str(exc):
            raise
        logger.warning("Cloudinary preset issue detected; retrying explicit signed upload")
        # Explicitly force signed upload path and clear preset.
        result = cloudinary.uploader.upload(
            file_path,
            unsigned=False,
            upload_preset="",
            **upload_kwargs,
        )
    finally:
        if previous_preset is not None:
            os.environ["CLOUDINARY_UPLOAD_PRESET"] = previous_preset

    return result["secure_url"]


def get_duration(path: str) -> float:
    r = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        capture=True,
    )
    return float(r.stdout.strip())


def render_black_clip(duration: float, out_path: str) -> None:
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=black:size={TARGET_W}x{TARGET_H}:rate=24",
            "-t",
            f"{duration:.4f}",
            *ENCODER_ARGS,
            "-an",
            out_path,
        ]
    )


def render_video_clip(src: str, duration: float, out_path: str) -> None:
    _run([
        "ffmpeg",
        "-y",
        "-i",
        src,
        "-t",
        f"{duration:.4f}",
        "-vf",
        VF_SCALE,
        *ENCODER_ARGS,
        "-an",
        out_path,
    ])


def render_job(job: dict) -> str:
    job_id = job["id"]
    logger.info("Rendering job %s (%s / %s)", job_id, job.get("subject"), job.get("medium"))

    with tempfile.TemporaryDirectory(prefix=f"vf_{job_id}_") as tmpdir:
        audio_path = os.path.join(tmpdir, "audio.wav")

        append_step(job_id, "local_audio_download", "started")
        r = requests.get(job.get("audio_url") or "", timeout=120)
        r.raise_for_status()
        with open(audio_path, "wb") as f:
            f.write(r.content)
        audio_dur = get_duration(audio_path)
        append_step(job_id, "local_audio_download", "done", f"{audio_dur:.1f}s")

        scenes = job.get("scenes_data") or []
        scene_paths = [s.get("video_path") for s in scenes if s.get("video_path") and os.path.exists(s.get("video_path"))]

        append_step(job_id, "local_clip_rendering", "started", f"audio={audio_dur:.1f}s scenes={len(scene_paths)}")
        clips_dir = os.path.join(tmpdir, "clips")
        os.makedirs(clips_dir, exist_ok=True)

        clip_paths: list[str] = []
        total_dur = 0.0
        idx = 0
        while total_dur < audio_dur:
            remaining = audio_dur - total_dur
            seg_dur = min(8.0, remaining)
            out = os.path.join(clips_dir, f"clip_{idx:04d}.mp4")

            if scene_paths:
                src = scene_paths[idx % len(scene_paths)]
                try:
                    src_dur = get_duration(src)
                    seg_dur = min(seg_dur, src_dur)
                    render_video_clip(src, seg_dur, out)
                except Exception:
                    render_black_clip(seg_dur, out)
            else:
                render_black_clip(seg_dur, out)

            clip_paths.append(out)
            total_dur += seg_dur
            idx += 1

        append_step(job_id, "local_clip_rendering", "done", f"clips={len(clip_paths)}")

        concat_file = os.path.join(tmpdir, "concat.txt")
        with open(concat_file, "w", encoding="utf-8") as f:
            for cp in clip_paths:
                safe = os.path.abspath(cp).replace("'", "\\'")
                f.write(f"file '{safe}'\n")

        append_step(job_id, "local_final_merge", "started")
        final_path = os.path.join(tmpdir, "final.mp4")
        _run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                concat_file,
                "-i",
                audio_path,
                "-r",
                "24",
                "-vf",
                "format=yuv420p,setsar=1",
                *ENCODER_ARGS,
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-t",
                str(audio_dur),
                final_path,
            ]
        )
        append_step(job_id, "local_final_merge", "done")

        append_step(job_id, "final_video_upload", "started")
        video_url = cloudinary_upload(final_path)
        append_step(job_id, "final_video_upload", "done", video_url)
        return video_url


def run_worker() -> None:
    _ensure_env()
    if not _has_command("ffmpeg") or not _has_command("ffprobe"):
        raise RuntimeError("FFmpeg/ffprobe not found in PATH. Install FFmpeg and ensure it's available.")

    logger.info("Local worker started | GPU: %s", "YES" if USE_GPU else "NO")
    logger.info("Polling every %ss for jobs with status=awaiting_local_worker", POLL_INTERVAL)

    while True:
        try:
            jobs = get_pending_jobs()
            if not jobs:
                time.sleep(POLL_INTERVAL)
                continue

            logger.info("%s job(s) in queue", len(jobs))
            for job in jobs:
                job_id = job["id"]
                update_job_status(job_id, {"status": "processing", "error_message": None})
                try:
                    video_url = render_job(job)
                    update_job_status(job_id, {"status": "completed", "video_url": video_url})
                    logger.info("Job %s completed -> %s", job_id, video_url)
                except Exception as exc:
                    logger.exception("Job %s failed", job_id)
                    update_job_status(job_id, {"status": "failed", "error_message": str(exc)})

        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
            break
        except Exception:
            logger.exception("Worker loop error")
            time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_worker()
