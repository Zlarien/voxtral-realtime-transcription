# Transcription en direct avec Voxtral

Un script Python qui écoute le micro et affiche ce que vous dites, phrase par phrase, avec le modèle Voxtral de Mistral.

[English version](README.md)

## Essayer

Python 3.12, essayé sous Windows.

```bash
git clone https://github.com/Zlarien/voxtral-realtime-transcription.git
cd voxtral-realtime-transcription
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Linux : .venv/bin/python (installer portaudio19-dev avant)
```

Mettez `MISTRAL_API_KEY` dans un fichier `.env`, puis lancez `.venv/Scripts/python main.py`, ou `.venv/Scripts/python main.py --source fr` pour fixer la langue. Ctrl+C arrête le script. Sans clé, il s'arrête tout de suite et le dit.

## Comment ça marche

Le micro est découpé en phrases par un détecteur de voix. Chaque phrase part à l'API de Mistral, avec trois essais en cas d'erreur, et le texte s'affiche dans le terminal.

À lire d'abord : [pipeline.py](pipeline.py), [audio_capture.py](audio_capture.py), [transcriber.py](transcriber.py).

## Limites

- Le son part chez Mistral : rien ne marche hors ligne.
- Le texte arrive après chaque pause, pas mot par mot.
- Aucun test automatique, et aucune transcription vérifiée avec une vraie clé et un vrai micro pour cette page.
