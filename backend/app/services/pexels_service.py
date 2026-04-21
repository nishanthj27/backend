"""
PexelsService — stock video search with semantic re-ranking.
Pexels free API: 200 req/hr, 20,000 req/month.
"""

import logging
import os
import requests
from functools import lru_cache

from app.core.config import settings

logger = logging.getLogger(__name__)

HEADERS = {"Authorization": settings.PEXELS_API_KEY}
CACHE_DIR = "/tmp/videoforge_video_cache"
os.makedirs(CACHE_DIR, exist_ok=True)


class PexelsService:

    def search(self, query: str, per_page: int = 5, orientation: str = "landscape") -> list[dict]:
        """Search Pexels for videos matching the query."""
        try:
            resp = requests.get(
                "https://api.pexels.com/videos/search",
                headers=HEADERS,
                params={"query": query, "per_page": per_page, "orientation": orientation},
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json().get("videos", [])
        except Exception as exc:
            logger.warning(f"Pexels search failed for '{query}': {exc}")
            return []

    def pick_best(
        self,
        videos: list[dict],
        min_duration: float = 5.0,
        preferred_width: int = 1920,
    ) -> dict | None:
        """
        Pick the best video file:
        - Must be landscape (16:9 or close)
        - Prefer HD (1920x1080 or 1280x720)
        - Prefer duration >= min_duration
        """
        if not videos:
            return None

        scored = []
        for video in videos:
            for vf in video.get("video_files", []):
                w, h = vf.get("width", 0), vf.get("height", 1)
                try:
                    w = int(w or 0)
                    h = int(h or 1)
                except Exception:
                    w, h = 0, 1
                if h == 0:
                    continue
                ratio = w / h
                if not (1.55 <= ratio <= 1.85):   # 16:9 ± tolerance
                    continue

                score = 0.0
                if video.get("duration", 0) >= min_duration:
                    score += 10
                if w >= 1920:
                    score += 5
                elif w >= 1280:
                    score += 3
                quality = str(vf.get("quality") or "")
                if "HD" in quality.upper():
                    score += 2

                scored.append((score, video, vf))

        if not scored:
            # Fallback: just grab first available file
            video = videos[0]
            vf = (video.get("video_files") or [{}])[0]
            return {"video": video, "file": vf}

        scored.sort(key=lambda x: x[0], reverse=True)
        _, video, vf = scored[0]
        return {"video": video, "file": vf}

    def download_video(self, video_data: dict, job_id: str, scene_idx: int) -> str | None:
        """Download video to temp cache. Returns local path."""
        if not video_data:
            return None

        url = (video_data.get("file") or {}).get("link")
        if not url:
            return None
        filename = f"{job_id}_scene_{scene_idx:04d}.mp4"
        filepath = os.path.join(CACHE_DIR, filename)

        if os.path.exists(filepath):
            logger.info(f"⚡ Cache hit: {filename}")
            return filepath

        logger.info(f"⬇️  Downloading scene {scene_idx} from Pexels…")
        try:
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(filepath, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            return filepath
        except Exception as exc:
            logger.error(f"Download failed: {exc}")
            return None

    def fetch_for_scene(
        self,
        keywords: list[str],
        scene_text: str,
        duration: float,
        job_id: str,
        scene_idx: int,
    ) -> str | None:
        """Try each keyword until a suitable video is found."""
        for kw in keywords:
            results = self.search(kw)
            best = self.pick_best(results, min_duration=duration)
            if best:
                return self.download_video(best, job_id, scene_idx)
        logger.warning(f"No video found for scene {scene_idx}: {keywords}")
        return None
