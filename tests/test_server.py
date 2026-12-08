"""
Tests de l'API en mode factice (TUTOR_MOCK=1) : aucun modèle nécessaire.
"""
import io
import json
import math
import struct
import wave

import pytest
from fastapi.testclient import TestClient

from conftest import TEST_PIN


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import config
    import parent_log
    monkeypatch.setattr(config, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(parent_log, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "AUDIO_CACHE_DIR", tmp_path / "audio")
    import server
    server.sessions._failures.clear()
    return TestClient(server.app)


def login(client) -> dict:
    r = client.post("/api/auth", json={"pin": TEST_PIN})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_wav(seconds=1.0, rate=16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"".join(
            struct.pack("<h", int(6000 * math.sin(2 * math.pi * 220 * i / rate)))
            for i in range(int(rate * seconds))))
    return buf.getvalue()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mock"] is True


def test_web_client_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Hibou" in r.text
    assert "Content-Security-Policy" in r.headers


def test_chat_requires_session(client):
    assert client.post("/api/chat", json={"message": "allô"}).status_code == 401


def test_wrong_pin_then_lockout(client):
    for _ in range(5):
        assert client.post("/api/auth", json={"pin": "0001"}).status_code == 401
    assert client.post("/api/auth", json={"pin": TEST_PIN}).status_code == 429


def test_chat_streams_and_logs(client, tmp_path):
    headers = login(client)
    with client.stream("POST", "/api/chat", json={"message": "3/4 + 1/2?"}, headers=headers) as r:
        assert r.status_code == 200
        body = "".join(r.iter_text())
    deltas = [json.loads(line[6:])["delta"] for line in body.splitlines()
              if line.startswith("data: ") and '"delta"' in line]
    assert len(deltas) > 3
    assert "event: done" in body
    journal = list((tmp_path / "logs").glob("journal_parental_*.jsonl"))
    assert journal and "3/4 + 1/2?" in journal[0].read_text(encoding="utf-8")


def test_voice_roundtrip(client, monkeypatch):
    import server
    # Un son de synthèse n'est pas de la parole pour webrtcvad : on simule la détection
    monkeypatch.setattr(server, "has_speech", lambda _: True)
    headers = login(client)
    r = client.post("/api/voice", headers=headers,
                    files={"audio": ("q.wav", make_wav(), "audio/wav")})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["transcript"]
    assert data["reply"]
    assert data["audio_b64"]


def test_voice_silence_is_rejected_gently(client, monkeypatch):
    import server
    monkeypatch.setattr(server, "has_speech", lambda _: False)
    headers = login(client)
    r = client.post("/api/voice", headers=headers,
                    files={"audio": ("q.wav", make_wav(), "audio/wav")})
    assert r.status_code == 200
    assert r.json()["transcript"] == ""


def test_tts_returns_wav(client):
    headers = login(client)
    r = client.post("/api/tts", json={"text": "Bonjour"}, headers=headers)
    assert r.status_code == 200
    assert r.content[:4] == b"RIFF"


def test_logout_revokes(client):
    headers = login(client)
    assert client.post("/api/logout", headers=headers).status_code == 200
    assert client.post("/api/tts", json={"text": "x"}, headers=headers).status_code == 401
