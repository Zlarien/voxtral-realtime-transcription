# Transcription Temps Réel Voxtral (Python)

[Read English version](README.md)

Transcription micro en temps réel avec **Mistral Voxtral Mini Transcribe V2**.

## Fonctionnalités

- Capture micro temps réel avec `PyAudio`
- Détection d'activité vocale (VAD) avec `webrtcvad`
- Pipeline asynchrone pour réduire la latence
- Stratégie de retry robuste en cas d'erreurs API temporaires
- Paramétrage orienté sécurité (`.env`, `.gitignore`, pas de logs de secrets)

## Architecture

```text
Microphone -> Segmentation VAD -> Transcription Voxtral -> Affichage terminal
```

Modules principaux :

- `audio_capture.py` : capture micro + segmentation VAD
- `transcriber.py` : appels API Voxtral + retries
- `pipeline.py` : orchestration asynchrone
- `main.py` : point d'entrée CLI + arrêt propre

## Prérequis

- Python 3.10+
- PortAudio (nécessaire pour PyAudio)
- Clé API Mistral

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

Configurer dans `.env` :

- `MISTRAL_API_KEY`
- `SOURCE_LANGUAGE` (optionnel, sinon auto-détection)

## Utilisation

```bash
python main.py
python main.py --source fr
python main.py --verbose
```

Arrêt propre avec `Ctrl+C`.

## Notes sécurité

- Ne jamais commit le fichier `.env` ni une clé API.
- Si un token fuite, le révoquer/rotater immédiatement.
- Ne pas logger les headers ou payloads sensibles en debug.
- Les segments audio capturés sont envoyés à l'API Mistral pour transcription.

## Dépannage

- **Erreur d'installation PyAudio** : installer PortAudio d'abord.
- **Pas d'entrée micro** : vérifier le périphérique d'entrée par défaut / permissions.
- **429 ou erreurs temporaires API** : retries automatiques avec backoff.

## Licence

MIT (ou votre licence préférée).
