"""Voxtral transcription module (pure STT, no translation/TTS)."""

from __future__ import annotations

import io
import wave
import asyncio

from loguru import logger
from mistralai import Mistral
from mistralai.models import File as MistralFile

from config import AudioSettings, MistralSettings


class Transcriber:
    """Wrap Mistral Voxtral transcription API with robust retries."""

    def __init__(
        self,
        mistral_settings: MistralSettings,
        audio_settings: AudioSettings,
    ) -> None:
        self._cfg = mistral_settings
        self._audio = audio_settings
        self._client = Mistral(api_key=self._cfg.api_key)
        logger.info("Transcriber initialised (Voxtral)")

    # ------------------------------------------------------------------
    # Batch transcription (one complete segment → text)
    # ------------------------------------------------------------------

    async def transcribe_segment(self, pcm_bytes: bytes) -> str:
        """Transcribe a VAD-delimited speech segment.

        Converts raw PCM to an in-memory WAV, then sends it to the
        Voxtral batch endpoint for maximum accuracy.

        Returns the transcribed text (in the original spoken language).
        """
        wav_bytes = self._pcm_to_wav(pcm_bytes)

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                response = await self._client.audio.transcriptions.complete_async(
                    model=self._cfg.transcription_model,
                    file=MistralFile(content=wav_bytes, file_name="segment.wav"),
                    **({"language": self._cfg.source_language} if self._cfg.source_language else {}),
                )
                text = response.text.strip()
                logger.debug(f"Transcription: {text[:80]}{'…' if len(text) > 80 else ''}")
                return text

            except Exception as exc:
                if attempt == max_attempts:
                    logger.exception("Voxtral transcription failed after retries")
                    return ""
                backoff = 0.4 * attempt
                logger.warning(
                    f"Transcription attempt {attempt}/{max_attempts} failed: {type(exc).__name__}; retrying in {backoff:.1f}s"
                )
                await asyncio.sleep(backoff)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _pcm_to_wav(self, pcm_bytes: bytes) -> bytes:
        """Wrap raw 16-bit PCM in a WAV header (in-memory)."""
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self._audio.channels)
            wf.setsampwidth(self._audio.format_width)
            wf.setframerate(self._audio.sample_rate)
            wf.writeframes(pcm_bytes)
        return buf.getvalue()
