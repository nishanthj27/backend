"""
AIService — wraps Groq API (LLaMA 3.1) for all LLM tasks:
  • Script generation
  • Keyword extraction
  • SEO title / description / tags
  • Thumbnail concept
  • Content variations
  • Video search queries

Groq free tier: 14,400 req/day, ~6,000 tokens/min — more than enough.
"""

import json
import logging
import re
from typing import Literal

from groq import AsyncGroq
from app.core.config import settings

logger = logging.getLogger(__name__)


class AIService:
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL

    # ── Internal LLM call ─────────────────────────────────────────────

    async def _chat(self, system: str, user: str, temperature: float = 0.7, max_tokens: int = 1024) -> str:
        try:
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content.strip()
        except Exception as exc:
            logger.error(f"Groq API error: {exc}")
            raise

    async def _chat_json(self, system: str, user: str, temperature: float = 0.3) -> dict:
        """LLM call that expects JSON output."""
        system_json = system + "\n\nIMPORTANT: Respond with valid JSON ONLY. No markdown, no explanation."
        raw = await self._chat(system_json, user, temperature, max_tokens=2048)
        # Strip any residual markdown fences
        raw = re.sub(r"```json|```", "", raw).strip()
        return json.loads(raw)

    # ── Script generation ─────────────────────────────────────────────

    async def generate_script(
        self,
        subject: str,
        medium: str,
        language: Literal["Tamil", "English", "Tanglish"] = "Tamil",
        topic_hints: str | None = None,
        target_seconds: int = 90,
    ) -> str:
        word_target = int(target_seconds * 2.2)   # ~130 wpm Tamil, ~150 wpm English

        lang_instruction = {
            "Tamil": "Write in Tamil language (Tamil script). Natural, friendly spoken style.",
            "English": "Write in clear, conversational English.",
            "Tanglish": "Write in Tanglish (Tamil meaning in English letters, mixed naturally).",
        }[language]

        system = f"""You are a YouTube script writer for TN Kalvi Hub, an educational Tamil channel.
{lang_instruction}
Tone: friendly, enthusiastic, like a young teacher explaining to students.
Always include: channel intro, subscribe CTA, step-by-step explanation, outro.
Target length: ~{word_target} words."""

        user = f"""Write a YouTube script for:
Subject: {subject}
Medium: {medium}
{f'Extra context: {topic_hints}' if topic_hints else ''}

The video explains how to download the 2026-2027 academic year {subject} textbook in {medium} medium for free from the official government site."""

        return await self._chat(system, user, temperature=0.75, max_tokens=2000)

    # ── Keyword extraction for stock video search ─────────────────────

    async def extract_keywords(self, script_chunk: str) -> list[str]:
        """Extract 3-5 visual search keywords for a script chunk."""
        data = await self._chat_json(
            system="""You extract visual search keywords from educational YouTube script chunks.
Return JSON: {"keywords": ["2-4 word phrase", ...]} with exactly 3-5 items.
Keywords must be concrete visuals (what a camera can show).
Only English output, no abstract concepts.""",
            user=f"Script chunk:\n{script_chunk}",
            temperature=0.2,
        )
        return data.get("keywords", ["student studying", "textbook", "education"])

    # ── SEO optimization ──────────────────────────────────────────────

    async def generate_seo(
        self,
        script: str,
        subject: str,
        channel_name: str = "TN Kalvi Hub",
    ) -> dict:
        snippet = script[:800]
        data = await self._chat_json(
            system="""You are a YouTube SEO expert specializing in Tamil educational content.
Generate optimized metadata that maximizes click-through rate and search visibility.
Return JSON with keys: title, description, tags (array of 15 strings), chapters (array of {time, label}).
Title: under 70 chars, include year, subject, key benefit.
Description: 200-300 words, keyword-rich, include timestamps placeholder.""",
            user=f"""Channel: {channel_name}
Subject: {subject}
Script preview: {snippet}
Academic year: 2026-2027""",
        )
        return data

    # ── Thumbnail concept ─────────────────────────────────────────────

    async def generate_thumbnail_concept(
        self,
        subject: str,
        seo_title: str,
        style: Literal["bold", "minimal", "colorful"] = "bold",
    ) -> dict:
        data = await self._chat_json(
            system="""You design YouTube thumbnail text layouts.
Return JSON: {
  "headline": "big text (max 4 words)",
  "subtext": "smaller supporting text",
  "cta_badge": "badge text like FREE or 2026",
  "color_scheme": {"bg": "#hex", "headline": "#hex", "accent": "#hex"},
  "emoji": "single relevant emoji",
  "layout_hint": "text on left | text on right | center"
}""",
            user=f"Subject: {subject}\nTitle: {seo_title}\nStyle: {style}",
            temperature=0.6,
        )
        return data

    # ── Content variations ────────────────────────────────────────────

    async def generate_variations(
        self,
        original: str,
        num_variations: int = 3,
        tone: Literal["formal", "casual", "energetic"] = "casual",
    ) -> list[str]:
        data = await self._chat_json(
            system=f"""You rewrite YouTube scripts in different styles for A/B testing.
Tone requested: {tone}.
Return JSON: {{"variations": ["full variation 1", "full variation 2", ...]}}
Each variation should be meaningfully different in opening, pacing, and wording.
Maintain the same subject and key information.""",
            user=f"Original script:\n{original}\n\nGenerate {num_variations} variations.",
            temperature=0.85,
        )
        return data.get("variations", [original])

    # ── Batch keyword generation (for pipeline worker) ────────────────

    async def batch_keywords(self, chunks: list[str]) -> list[list[str]]:
        """Process multiple chunks in one LLM call."""
        numbered = "\n".join(f"{i+1}. {c}" for i, c in enumerate(chunks))
        data = await self._chat_json(
            system=f"""Return JSON: {{"results": [["kw1","kw2","kw3"], ...]}}
Exactly {len(chunks)} inner arrays.
Each array: 3 English visual search phrases (2-4 words each) for stock video sites.
Understand Tamil/Tanglish input, output English only.""",
            user=f"Chunks:\n{numbered}",
            temperature=0.2,
        )
        results = data.get("results", [])
        # Pad/trim to match input length
        while len(results) < len(chunks):
            results.append(["education", "student learning", "textbook"])
        return results[:len(chunks)]
