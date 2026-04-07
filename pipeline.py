"""Voxtral pure-transcription async pipeline orchestrator."""

from __future__ import annotations

import asyncio

from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from audio_capture import AudioCapture
from config import AppConfig
from transcriber import Transcriber

console = Console()


class VoiceTranscriptionPipeline:
    """Async orchestrator for real-time speech-to-text transcription."""

    def __init__(self, config: AppConfig) -> None:
        self._cfg = config

        # Modules
        self._capture = AudioCapture(config.audio)
        self._transcriber = Transcriber(config.mistral, config.audio)
        self._transcription_q: asyncio.Queue[str] = asyncio.Queue(maxsize=100)

        # Background workers
        self._workers: list[asyncio.Task[None]] = []
        self._running = False

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Boot every stage and block until shutdown."""
        self._running = True
        logger.info("Pipeline starting…")

        await self._capture.start()

        self._workers = [
            asyncio.create_task(self._capture_loop(), name="capture"),
            asyncio.create_task(self._display_loop(), name="display"),
        ]

        self._print_banner()

        # Wait until any worker crashes or gets cancelled
        try:
            done, _ = await asyncio.wait(
                self._workers, return_when=asyncio.FIRST_EXCEPTION
            )
            for task in done:
                if task.exception():
                    logger.error(f"Worker '{task.get_name()}' crashed: {task.exception()}")
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Gracefully tear down all stages."""
        if not self._running:
            return
        self._running = False
        logger.info("Pipeline shutting down…")

        await self._capture.stop()

        # Unblock queues
        try:
            self._transcription_q.put_nowait("")
        except asyncio.QueueFull:
            pass

        for task in self._workers:
            task.cancel()
        await asyncio.gather(*self._workers, return_exceptions=True)

        logger.info("Pipeline stopped")

    # ------------------------------------------------------------------
    # Stage workers
    # ------------------------------------------------------------------

    async def _capture_loop(self) -> None:
        """Stage 1: Mic → Voxtral transcription → queue."""
        async for segment in self._capture.speech_segments():
            if not self._running:
                break

            text = await self._transcriber.transcribe_segment(segment)
            if text:
                await self._transcription_q.put(text)

    async def _display_loop(self) -> None:
        """Stage 2: display transcription lines from queue."""
        while self._running:
            text = await self._transcription_q.get()
            if not text or not self._running:
                continue

            self._print_transcription(text)

    # ------------------------------------------------------------------
    # Console output
    # ------------------------------------------------------------------

    def _print_banner(self) -> None:
        src = self._cfg.mistral.source_language or "auto"
        banner = Text.assemble(
            ("Voxtral Real-time Transcription\n", "bold cyan"),
            (f"  source language: {src}\n", "dim"),
            ("  Press Ctrl+C to stop\n", "dim italic"),
        )
        console.print(Panel(banner, border_style="cyan"))

    @staticmethod
    def _print_transcription(text: str) -> None:
        console.print(f"  [bold white]📝 [/]{text}")
