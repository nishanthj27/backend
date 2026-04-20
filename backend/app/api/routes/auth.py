"""
Auth routes.
Registration / Login are handled by Supabase on the frontend.
These endpoints provide server-side profile management and usage stats.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr

from app.api.deps import get_current_user
from app.core.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


class ProfileUpdate(BaseModel):
    display_name: str | None = None
    youtube_channel: str | None = None
    default_language: str = "Tamil"
    default_medium: str = "English"


@router.get("/me")
async def get_profile(user: dict = Depends(get_current_user)):
    """Return current user profile + job stats."""
    db = get_db()

    jobs_result = (
        db.table("jobs")
        .select("status")
        .eq("user_id", user["id"])
        .execute()
    )

    jobs = jobs_result.data or []
    stats = {
        "total": len(jobs),
        "completed": sum(1 for j in jobs if j["status"] == "completed"),
        "processing": sum(1 for j in jobs if j["status"] == "processing"),
        "failed": sum(1 for j in jobs if j["status"] == "failed"),
    }

    return {"user": user, "stats": stats}


@router.patch("/me")
async def update_profile(
    payload: ProfileUpdate,
    user: dict = Depends(get_current_user),
):
    """Update user metadata stored in Supabase."""
    db = get_db()
    db.auth.admin.update_user_by_id(
        user["id"],
        {"user_metadata": payload.model_dump(exclude_none=True)},
    )
    return {"message": "Profile updated"}


@router.get("/usage")
async def get_usage(user: dict = Depends(get_current_user)):
    """Return API usage logs for the current user."""
    db = get_db()
    result = (
        db.table("usage_logs")
        .select("*")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return {"logs": result.data}
