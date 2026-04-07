# Voxtral Real-time Transcription (Python)

[Lire la version française](README.fr.md)

Real-time microphone transcription using **Mistral Voxtral Mini Transcribe V2**.

## Features

- Real-time microphone capture with `PyAudio`
- Voice Activity Detection with `webrtcvad` to segment speech
- Async pipeline for low-latency transcription
- Robust retry strategy on transient API failures
- Security-first defaults (`.env`, `.gitignore`, no secret logging)

## Architecture

```text
Microphone -> VAD segmentation -> Voxtral transcription -> terminal output
```

Main modules:

- `audio_capture.py`: microphone capture + VAD segmentation
- `transcriber.py`: Voxtral API calls with retries
- `pipeline.py`: async orchestration between capture and display
- `main.py`: CLI entry point + graceful shutdown

## Requirements

- Python 3.10+
- PortAudio (required by PyAudio)
- Mistral API key

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows PowerShell

pip install -r requirements.txt
```

## Configuration

```bash
cp .env.example .env
```

Set in `.env`:

- `MISTRAL_API_KEY`
- optional `SOURCE_LANGUAGE` (or empty for auto-detect)

## Usage

```bash
python main.py
python main.py --source fr
python main.py --verbose
```

Press `Ctrl+C` to stop cleanly.

## Security notes

- Never commit `.env` or API keys.
- If a token is leaked, rotate it immediately.
- Avoid debug logs containing request headers or payloads.
- This app sends captured speech segments to Mistral API for transcription.

## Troubleshooting

- **PyAudio install error**: install PortAudio first.
- **No microphone input**: verify default input device / permissions.
- **429 or transient API failures**: retries are automatic with backoff.

## License

MIT (or your preferred license).
