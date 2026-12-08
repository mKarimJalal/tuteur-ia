"""
Détection de parole (webrtcvad) avant Whisper : évite de transcrire un silence,
ce qui fait parfois « halluciner » Whisper. Optionnel : si webrtcvad n'est pas
installé, on considère qu'il y a de la parole.
"""
import wave
from pathlib import Path

FRAME_MS = 30


def has_speech(wav_path: Path, aggressiveness: int = 2, min_ratio: float = 0.1) -> bool:
    try:
        import webrtcvad
    except ImportError:
        return True

    vad = webrtcvad.Vad(aggressiveness)
    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        if rate not in (8000, 16000, 32000, 48000) or wf.getnchannels() != 1:
            return True
        frame_bytes = int(rate * FRAME_MS / 1000) * 2
        pcm = wf.readframes(wf.getnframes())

    frames = [pcm[i:i + frame_bytes] for i in range(0, len(pcm) - frame_bytes + 1, frame_bytes)]
    if not frames:
        return False
    voiced = sum(1 for f in frames if vad.is_speech(f, rate))
    return voiced / len(frames) >= min_ratio
