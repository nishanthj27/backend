"""
StorageService — Cloudinary wrapper for media upload + URL generation.
Free tier: 25 GB storage, 25 GB monthly bandwidth.
"""

import logging
from pathlib import Path
from typing import Literal

import cloudinary
import cloudinary.uploader
import cloudinary.api

from app.core.config import settings

logger = logging.getLogger(__name__)

# Configure once at import
cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)

ResourceType = Literal["video", "raw", "image"]


class StorageService:

    def upload_file(
        self,
        file_path: str,
        public_id: str,
        resource_type: ResourceType = "raw",
        folder: str = "videoforge",
        tags: list[str] | None = None,
    ) -> dict:
        """
        Upload a local file to Cloudinary.
        Returns the full response dict (includes secure_url, duration, etc.)
        """
        extra: dict = {}
        if tags:
            extra["tags"] = tags

        logger.info(f"⬆️  Uploading {Path(file_path).name} → Cloudinary ({resource_type})")

        result = cloudinary.uploader.upload(
            file_path,
            public_id=f"{folder}/{public_id}",
            resource_type=resource_type,
            overwrite=True,
            **extra,
        )

        logger.info(f"✅ Uploaded: {result['secure_url']}")
        return result

    def upload_video(self, file_path: str, job_id: str) -> str:
        """Upload a video and return its secure URL."""
        result = self.upload_file(
            file_path,
            public_id=f"videos/{job_id}",
            resource_type="video",
            tags=["video", "generated"],
        )
        return result["secure_url"]

    def upload_audio(self, file_path: str, job_id: str) -> str:
        """Upload audio and return its secure URL."""
        result = self.upload_file(
            file_path,
            public_id=f"audio/{job_id}",
            resource_type="video",   # Cloudinary uses 'video' for audio too
            tags=["audio"],
        )
        return result["secure_url"]

    def delete_file(self, public_id: str, resource_type: ResourceType = "raw"):
        """Delete a file from Cloudinary (used during cleanup)."""
        try:
            cloudinary.uploader.destroy(public_id, resource_type=resource_type)
            logger.info(f"🗑️  Deleted Cloudinary asset: {public_id}")
        except Exception as exc:
            logger.warning(f"Failed to delete {public_id}: {exc}")

    def get_transformed_video_url(
        self,
        public_id: str,
        width: int = 1920,
        height: int = 1080,
        quality: str = "auto",
    ) -> str:
        """
        Return a Cloudinary transformation URL.
        This is the 'cloud mode' — no local FFmpeg needed!
        Cloudinary performs the resize/crop in the CDN.
        """
        return cloudinary.utils.cloudinary_url(
            public_id,
            resource_type="video",
            transformation=[
                {"width": width, "height": height, "crop": "pad", "background": "black"},
                {"quality": quality},
                {"fetch_format": "mp4"},
            ],
        )[0]
