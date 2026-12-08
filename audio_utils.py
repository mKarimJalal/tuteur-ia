"""
Utilitaires audio côté serveur : vérification et conversion en WAV 16 kHz mono.
Le client tablette envoie déjà du WAV 16 kHz; ffmpeg sert de filet de sécurité.
"""
import shutil
import subprocess
import wave
from pathlib import Path


def is_wav_16k_mono(path: Path) -> bool:
    try:
        with wave.open(str(path), "rb") as wf:
            return (wf.getframerate() == 16000 and wf.getnchannels() == 1
                    and wf.getsampwidth() == 2)
    except (wave.Error, EOFError):
        return False


def wav_duration_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def ensure_wav_16k(src: Path) -> Path:
    """Retourne un WAV 16 kHz mono 16 bits, en convertissant avec ffmpeg au besoin."""
    if is_wav_16k_mono(src):
        return src
    if not shutil.which("ffmpeg"):
        raise RuntimeError("Audio non WAV 16 kHz et ffmpeg introuvable sur le serveur")
    dst = src.with_suffix(".16k.wav")
    result = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
         "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)],
        capture_output=True, text=True, timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Conversion ffmpeg échouée : {result.stderr[:200]}")
    return dst
