#!/usr/bin/env python3
"""
Voxtral Real-time Transcription — Entry Point

Real-time voice transcription pipeline:
    Microphone -> Voxtral (transcribe) -> terminal output

Usage:
    python main.py
    python main.py --source fr
"""

from __future__ import annotations

import argparse
import asyncio
import signal
import sys

from loguru import logger


def _configure_logging(verbose: bool = False) -> None:
    """Set up loguru with sensible defaults."""
    logger.remove()  # remove default stderr handler
    level = "DEBUG" if verbose else "INFO"
    logger.add(
        sys.stderr,
        level=level,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan> - "
            "<level>{message}</level>"
        ),
        colorize=True,
    )
    logger.add(
        "voxtral_transcription.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Real-time voice transcription: Mic -> Voxtral",
    )
    parser.add_argument(
        "--source", "-s",
        default=None,
        help="Source language ISO code (e.g. fr, es, de). Omit for auto-detect.",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args()


async def _run(args: argparse.Namespace) -> None:
    """Build config, apply CLI overrides, and run the pipeline."""
    import os

    # Apply CLI overrides BEFORE config loads from env
    if args.source is not None:
        os.environ["SOURCE_LANGUAGE"] = args.source

    # Import after env overrides so dataclass defaults pick them up
    from config import AppConfig
    from pipeline import VoiceTranscriptionPipeline

    config = AppConfig()
    pipeline = VoiceTranscriptionPipeline(config)

    # Graceful shutdown on SIGINT / SIGTERM
    loop = asyncio.get_running_loop()

    def _shutdown() -> None:
        logger.info("Interrupt received — shutting down…")
        asyncio.ensure_future(pipeline.stop())

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _shutdown)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler — fall back
            signal.signal(sig, lambda *_: _shutdown())

    await pipeline.start()


def main() -> None:
    args = _parse_args()
    _configure_logging(verbose=args.verbose)

    logger.info("Voxtral transcriber starting")

    try:
        asyncio.run(_run(args))
    except KeyboardInterrupt:
        logger.info("Exited")
    except Exception:
        logger.exception("Fatal error")
        sys.exit(1)


if __name__ == "__main__":
    main()
