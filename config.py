"""
Voice Translator — Configuration Module

Centralized settings loaded from environment variables with validation.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from loguru import logger

# ---------------------------------------------------------------------------
# Load .env from project root
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(_PROJECT_ROOT / ".env")


# ---------------------------------------------------------------------------
# Audio constants
# ---------------------------------------------------------------------------
AUDIO_FORMAT_WIDTH = 2  # 16-bit PCM → 2 bytes per sample
AUDIO_CHANNELS = 1  # mono (required by VAD + most speech APIs)
FRAME_DURATION_MS = 30  # WebRTC VAD accepts 10, 20, or 30 ms


@dataclass(frozen=True)
class AudioSettings:
    """Immutable audio capture configuration."""

    sample_rate: int = int(os.getenv("SAMPLE_RATE", "16000"))
    channels: int = AUDIO_CHANNELS
    format_width: int = AUDIO_FORMAT_WIDTH
    frame_duration_ms: int = FRAME_DURATION_MS
    vad_aggressiveness: int = int(os.getenv("VAD_AGGRESSIVENESS", "3"))
    silence_threshold_frames: int = int(os.getenv("SILENCE_THRESHOLD_FRAMES", "20"))

    @property
    def chunk_size(self) -> int:
        """Number of samples per audio frame (e.g. 480 for 16 kHz / 30 ms)."""
        return int(self.sample_rate * self.frame_duration_ms / 1000)

    @property
    def chunk_bytes(self) -> int:
        """Byte size of one audio frame."""
        return self.chunk_size * self.format_width * self.channels


@dataclass(frozen=True)
class MistralSettings:
    """Mistral API configuration."""

    api_key: str = os.getenv("MISTRAL_API_KEY", "")
    transcription_model: str = os.getenv("MISTRAL_TRANSCRIPTION_MODEL", "voxtral-mini-2602")
    source_language: str = os.getenv("SOURCE_LANGUAGE", "")


@dataclass
class AppConfig:
    """Top-level application configuration — validates on creation."""

    audio: AudioSettings = field(default_factory=AudioSettings)
    mistral: MistralSettings = field(default_factory=MistralSettings)

    def __post_init__(self) -> None:
        self._validate()

    # ------------------------------------------------------------------
    def _validate(self) -> None:
        errors: list[str] = []

        if not self.mistral.api_key:
            errors.append("MISTRAL_API_KEY is not set.")
        if self.audio.sample_rate not in (8000, 16000, 32000, 48000):
            errors.append(
                f"SAMPLE_RATE={self.audio.sample_rate} unsupported by WebRTC VAD. "
                "Use 8000, 16000, 32000, or 48000."
            )
        if self.audio.vad_aggressiveness not in range(4):
            errors.append("VAD_AGGRESSIVENESS must be 0-3.")

        if errors:
            for e in errors:
                logger.error(e)
            sys.exit(1)

        logger.info("Configuration validated ✓")
        logger.debug(f"Audio: {self.audio.sample_rate} Hz, chunk={self.audio.chunk_size} samples")
        logger.debug(f"Mistral model: {self.mistral.transcription_model}")
