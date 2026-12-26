# Voxtral Real-time Transcription

A Python script that listens to your microphone and prints what you say, sentence by sentence, using Mistral's Voxtral model.

```console
$ python main.py
19:17:27 | INFO     | __main__:main - Voxtral transcriber starting
19:17:27 | ERROR    | config:_validate - MISTRAL_API_KEY is not set.
```

This is the run without a key. With a key, each sentence is printed after you pause.

[Version française](README.fr.md)

🇫🇷 Un script Python qui écoute le micro et affiche la transcription phrase par phrase avec le modèle Voxtral de Mistral (clé API nécessaire).

## Try it

Python 3.12, tested on Windows.

```bash
git clone https://github.com/Zlarien/voxtral-realtime-transcription.git
cd voxtral-realtime-transcription
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Linux: .venv/bin/python (install portaudio19-dev first)
```

Then put `MISTRAL_API_KEY` in a `.env` file (or in your environment) and run `.venv/Scripts/python main.py`, or `.venv/Scripts/python main.py --source fr`. Stop with Ctrl+C.

## How it works

```mermaid
flowchart LR
  A[Microphone] --> B[Voice activity detection]
  B --> C[Speech segment as WAV]
  C --> D[Voxtral API, 3 attempts]
  D --> E[Terminal]
```

Read first: [pipeline.py](pipeline.py), [audio_capture.py](audio_capture.py), [transcriber.py](transcriber.py).

## Tests

No automated tests.

## Limits

- Audio is sent to Mistral's API: it does not work offline.
- Text appears after each pause, not word by word.
- The code is written for `mistralai` 1.x: `requirements.txt` stops below 2.
- A transcription with a real key and microphone was not checked for this page.
