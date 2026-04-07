"""
Voice Translator — Audio Capture Module

Async microphone capture with WebRTC VAD for speech segmentation.
Bridges PyAudio's blocking I/O into asyncio via a callback + queue pattern.
"""

from __future__ import annotations

import asyncio
import threading
from collections import deque
from typing import AsyncIterator, Mapping

import pyaudio
import webrtcvad
from loguru import logger

from config import AudioSettings


class AudioCapture:
    """Real-time microphone capture with Voice Activity Detection.

    Yields complete speech segments (bytes) via an async iterator.
    Silent frames are discarded; a configurable tail keeps trailing
    context so sentences are never cut short.
    """

    def __init__(self, settings: AudioSettings) -> None:
        self._cfg = settings
        self._vad = webrtcvad.Vad(settings.vad_aggressiveness)

        # Async plumbing
        self._frame_queue: asyncio.Queue[bytes | None] = asyncio.Queue(maxsize=300)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._running = False

        # PyAudio handles (set in _audio_thread)
        self._pa: pyaudio.PyAudio | None = None
        self._stream: pyaudio.Stream | None = None
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Open the microphone and begin buffering frames."""
        self._loop = asyncio.get_running_loop()
        self._running = True

        self._thread = threading.Thread(target=self._audio_thread, daemon=True)
        self._thread.start()

        # Give PyAudio time to initialise the device
        await asyncio.sleep(0.4)
        logger.info("Microphone capture started")

    async def stop(self) -> None:
        """Cleanly shut down the audio stream."""
        self._running = False
        # Unblock any pending .get()
        await self._frame_queue.put(None)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("Microphone capture stopped")

    async def speech_segments(self) -> AsyncIterator[bytes]:
        """Yield complete speech segments detected by VAD.

        Each yielded value is raw PCM bytes of one utterance
        (including a small pre-roll buffer for natural onset).
        """
        pre_roll: deque[bytes] = deque(maxlen=10)  # ~300 ms at 30 ms/frame
        segment_frames: list[bytes] = []
        is_speaking = False
        silent_count = 0

        while self._running:
            frame = await self._frame_queue.get()
            if frame is None:
                break

            speech = self._is_speech(frame)
            pre_roll.append(frame)

            if speech:
                if not is_speaking:
                    # Speech onset — flush pre-roll into segment for context
                    is_speaking = True
                    segment_frames = list(pre_roll)
                    logger.debug("Speech detected — recording")
                else:
                    segment_frames.append(frame)
                silent_count = 0

            elif is_speaking:
                silent_count += 1
                segment_frames.append(frame)

                if silent_count >= self._cfg.silence_threshold_frames:
                    # Utterance ended
                    is_speaking = False
                    silent_count = 0
                    audio_bytes = b"".join(segment_frames)
                    duration_s = len(audio_bytes) / (
                        self._cfg.sample_rate * self._cfg.format_width * self._cfg.channels
                    )
                    logger.info(f"Speech segment captured — {duration_s:.1f}s")
                    yield audio_bytes
                    segment_frames = []

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _audio_callback(
        self,
        in_data: bytes | None,
        frame_count: int,
        time_info: Mapping[str, float],
        status_flags: int,
    ) -> tuple[None, int]:
        """PyAudio callback — runs in the audio thread."""
        if status_flags:
            logger.warning(f"PyAudio status flag: {status_flags}")

        if in_data and self._loop and self._running:
            # Schedule onto the asyncio queue (thread-safe)
            asyncio.run_coroutine_threadsafe(
                self._frame_queue.put(in_data), self._loop
            )

        return (None, pyaudio.paContinue)

    def _audio_thread(self) -> None:
        """Background thread that owns the PyAudio lifecycle."""
        try:
            self._pa = pyaudio.PyAudio()

            dev = self._pa.get_default_input_device_info()
            logger.info(f"Input device: {dev['name']}")

            self._stream = self._pa.open(
                format=pyaudio.paInt16,
                channels=self._cfg.channels,
                rate=self._cfg.sample_rate,
                input=True,
                frames_per_buffer=self._cfg.chunk_size,
                stream_callback=self._audio_callback,
            )
            self._stream.start_stream()

            # Keep thread alive while capturing
            while self._running and self._stream.is_active():
                threading.Event().wait(0.1)

        except Exception:
            logger.exception("Audio capture thread crashed")
        finally:
            self._cleanup()

    def _cleanup(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
        if self._pa is not None:
            try:
                self._pa.terminate()
            except Exception:
                pass

    def _is_speech(self, frame: bytes) -> bool:
        """Run WebRTC VAD on a single frame."""
        try:
            return self._vad.is_speech(frame, self._cfg.sample_rate)
        except Exception:
            # Malformed frame — treat as silence
            return False
