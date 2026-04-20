"""
TTS Service — Gemini TTS with multi-key round-robin fallback.
Falls back to edge-tts (free, no key) if all Gemini keys fail.
"""

import io
import logging
import wave
import asyncio

from app.core.config import settings

logger = logging.getLogger(__name__)


class TTSService:

    async def generate_audio(
        self,
        text: str,
        output_path: str,
        voice_name: str = "Puck",
        language: str = "Tamil",
    ) -> str:
        """Generate audio file from text. Returns the output_path on success."""

        # Try Gemini keys first
        if settings.google_api_keys:
            success = await self._try_gemini(text, output_path, voice_name)
            if success:
                return output_path

        # Fallback: edge-tts (Microsoft, completely free, no API key)
        logger.warning("Falling back to edge-tts")
        await self._edge_tts_fallback(text, output_path, language)
        return output_path

    async def _try_gemini(self, text: str, output_path: str, voice_name: str) -> bool:
        from google import genai
        from google.genai import types

        prompt = (
            f"[You are a professional Tamil young MALE educational YouTube presenter. "
            f"Same voice throughout. Friendly teaching tone. Clear pronunciation.]: {text}"
        )

        for i, api_key in enumerate(settings.google_api_keys):
            try:
                logger.info(f"🔑 Gemini TTS: trying key {i+1}/{len(settings.google_api_keys)}")
                client = genai.Client(api_key=api_key)

                response = client.models.generate_content(
                    model=settings.GEMINI_TTS_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=voice_name
                                )
                            )
                        ),
                    ),
                )

                audio_data = response.candidates[0].content.parts[0].inline_data.data

                with wave.open(output_path, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(audio_data)

                logger.info(f"✅ Gemini TTS success with key {i+1}")
                return True

            except Exception as exc:
                logger.warning(f"Gemini key {i+1} failed: {exc}")

        return False

    async def _edge_tts_fallback(self, text: str, output_path: str, language: str):
        """
        edge-tts: Microsoft Azure TTS, free, no API key.
        pip install edge-tts
        """
        try:
            import edge_tts

            voice_map = {
                "Tamil":   "ta-IN-ValluvarNeural",
                "English": "en-IN-PrabhatNeural",
                "Tanglish":"en-IN-PrabhatNeural",
            }
            voice = voice_map.get(language, "en-IN-PrabhatNeural")

            communicate = edge_tts.Communicate(text, voice)
            mp3_path = output_path.replace(".wav", "_tmp.mp3")
            await communicate.save(mp3_path)

            # Convert mp3 → wav using ffmpeg
            import subprocess
            subprocess.run(
                ["ffmpeg", "-y", "-i", mp3_path, "-ar", "24000", "-ac", "1", output_path],
                check=True, capture_output=True,
            )
            import os
            if os.path.exists(mp3_path):
                os.remove(mp3_path)

            logger.info("✅ edge-tts fallback success")
        except Exception as exc:
            logger.error(f"edge-tts fallback failed: {exc}")
            raise RuntimeError("All TTS methods failed") from exc
