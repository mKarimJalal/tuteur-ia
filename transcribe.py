"""
Transcription audio via whisper.cpp, côté serveur.
Deux modes :
- binaire local whisper-cli (développement sur ta machine actuelle);
- serveur whisper-server en HTTP (WHISPER_SERVER_URL, conteneur Docker).
"""
import subprocess
from pathlib import Path

import requests

from config import WHISPER_BIN, WHISPER_LANGUAGE, WHISPER_MODEL, WHISPER_SERVER_URL


class TranscriptionError(RuntimeError):
    pass


def _transcribe_http(audio_path: str, language: str) -> str:
    with open(audio_path, "rb") as f:
        r = requests.post(
            f"{WHISPER_SERVER_URL}/inference",
            files={"file": (Path(audio_path).name, f, "audio/wav")},
            data={"response_format": "json", "temperature": "0.0", "language": language},
            timeout=120,
        )
    if r.status_code != 200:
        raise TranscriptionError(f"whisper-server a répondu {r.status_code} : {r.text[:200]}")
    return r.json().get("text", "").strip()


def _transcribe_cli(audio_path: str, language: str) -> str:
    if not WHISPER_BIN.exists():
        raise FileNotFoundError(
            f"whisper.cpp non trouvé : {WHISPER_BIN}\n"
            "Compilez-le : voir docs/SETUP_GUIDE.md (cmake -B build && cmake --build build)"
        )
    if not WHISPER_MODEL.exists():
        raise FileNotFoundError(f"Modèle Whisper non trouvé : {WHISPER_MODEL}")

    result = subprocess.run(
        [str(WHISPER_BIN), "-m", str(WHISPER_MODEL), "-f", audio_path,
         "-l", language, "--no-timestamps"],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise TranscriptionError(f"Whisper a échoué : {result.stderr[:300]}")

    # Extraire le texte (ignorer les lignes de log)
    lines = result.stdout.strip().split("\n")
    return " ".join(
        line.strip() for line in lines if line.strip() and not line.startswith("[")
    ).strip()


def transcribe(audio_path: str, language: str = WHISPER_LANGUAGE) -> str:
    """
    Transcrit un fichier WAV (16 kHz, mono, 16 bits) en texte.

    Args:
        audio_path: Chemin du fichier WAV
        language: Langue (fr, en, auto)
    """
    if WHISPER_SERVER_URL:
        return _transcribe_http(audio_path, language)
    return _transcribe_cli(audio_path, language)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(transcribe(sys.argv[1]))
    else:
        print("Usage: python transcribe.py <fichier.wav>")
