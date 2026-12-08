"""
Façade utilisée par le serveur web : réel (modèles) ou factice (TUTOR_MOCK=1).
Le mode factice permet de tester l'API, la sécurité et la tablette sans
LM Studio, whisper.cpp ni Kokoro.
"""
import io
import math
import struct
import time
import wave
from typing import Iterator

from config import TUTOR_MOCK

MOCK_REPLY = ("Bonne question! Avant de calculer, dis-moi avec tes mots : "
              "qu'est-ce qu'on te demande de trouver? Quel est le premier petit pas?")


def prepare(query: str, history: list) -> tuple[list, str]:
    if TUTOR_MOCK:
        return [{"role": "user", "content": query}], "mock"
    from agents.orchestrator import prepare as real_prepare
    return real_prepare(query, history)


def stream_reply(messages: list, model: str) -> Iterator[str]:
    if TUTOR_MOCK:
        for word in MOCK_REPLY.split(" "):
            time.sleep(0.02)
            yield word + " "
        return
    from router import stream_text
    yield from stream_text(messages, model=model)


def transcribe(wav_path: str) -> str:
    if TUTOR_MOCK:
        return "Je comprends pas comment additionner trois quarts et un demi."
    from transcribe import transcribe as real_transcribe
    return real_transcribe(wav_path)


def synthesize(text: str) -> bytes:
    if TUTOR_MOCK:
        # Bip de 0,3 s : prouve que la lecture audio fonctionne sur la tablette
        rate, buf = 16000, io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(b"".join(
                struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / rate)))
                for i in range(int(rate * 0.3))))
        return buf.getvalue()
    from speak import synthesize_wav
    return synthesize_wav(text)


def llm_ready() -> bool:
    """Vérifie que LM Studio répond (appel léger sur /models)."""
    if TUTOR_MOCK:
        return True
    import requests
    from config import LLM_API_BASE
    try:
        return requests.get(f"{LLM_API_BASE}/models", timeout=3).status_code == 200
    except requests.RequestException:
        return False
