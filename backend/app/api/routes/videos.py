"""
Videos route — AI generation endpoints (script, SEO, thumbnail prompt, variations).
These are synchronous (fast) — Groq responds in < 2 s typically.
"""

import logging
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Literal

from app.api.deps import get_current_user
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)
router = APIRouter()
ai = AIService()


class ScriptRequest(BaseModel):
    subject: str = Field(..., example="12th Standard Chemistry")
    medium: str = Field(..., example="English")
    language: Literal["Tamil", "English", "Tanglish"] = "Tamil"
    topic_hints: str | None = None
    target_duration_seconds: int = Field(90, ge=30, le=600)


class SEORequest(BaseModel):
    script: str
    subject: str
    channel_name: str = "TN Kalvi Hub"


class ThumbnailRequest(BaseModel):
    subject: str
    seo_title: str
    style: Literal["bold", "minimal", "colorful"] = "bold"


class VariationRequest(BaseModel):
    original_script: str
    num_variations: int = Field(3, ge=1, le=5)
    tone: Literal["formal", "casual", "energetic"] = "casual"


@router.post("/generate-script")
async def generate_script(
    req: ScriptRequest,
    user: dict = Depends(get_current_user),
):
    """Generate a YouTube script using Groq LLaMA."""
    script = await ai.generate_script(
        subject=req.subject,
        medium=req.medium,
        language=req.language,
        topic_hints=req.topic_hints,
        target_seconds=req.target_duration_seconds,
    )
    return {"script": script, "word_count": len(script.split())}


@router.post("/generate-seo")
async def generate_seo(
    req: SEORequest,
    user: dict = Depends(get_current_user),
):
    """Generate optimized YouTube title, description, and tags."""
    result = await ai.generate_seo(
        script=req.script,
        subject=req.subject,
        channel_name=req.channel_name,
    )
    return result


@router.post("/generate-thumbnail")
async def generate_thumbnail_prompt(
    req: ThumbnailRequest,
    user: dict = Depends(get_current_user),
):
    """Generate a thumbnail text layout suggestion (text overlay logic)."""
    result = await ai.generate_thumbnail_concept(
        subject=req.subject,
        seo_title=req.seo_title,
        style=req.style,
    )
    return result


@router.post("/generate-variations")
async def generate_variations(
    req: VariationRequest,
    user: dict = Depends(get_current_user),
):
    """Generate N script variations for A/B testing."""
    variations = await ai.generate_variations(
        original=req.original_script,
        num_variations=req.num_variations,
        tone=req.tone,
    )
    return {"variations": variations}
