"""
Serveur du tuteur (FastAPI) : API + client web pour la tablette.

Points d'accès :
  GET  /health      état du serveur (sans NIP, réseau local seulement)
  POST /api/auth    NIP → jeton de session
  POST /api/logout  fin de session
  POST /api/chat    question texte → réponse en continu (Server-Sent Events)
  POST /api/voice   audio WAV de la tablette → transcription + réponse + audio
  POST /api/tts     texte → audio WAV (lecture à voix haute d'une réponse)
  GET  /            client web (web/index.html)

Lancement : python server.py  (HTTPS si les certificats mkcert existent)
"""
import base64
import json
import logging
import time
import uuid
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import iterate_in_threadpool, run_in_threadpool

import backend
import config
from audio_utils import ensure_wav_16k, wav_duration_seconds
from parent_log import log_exchange
from security import SessionStore, ip_allowed, verify_pin
from vad import has_speech

logging.basicConfig(level=config.LOG_LEVEL,
                    format="%(asctime)s %(levelname)s %(name)s : %(message)s")
log = logging.getLogger("tuteur")

app = FastAPI(title="Tuteur IA", docs_url=None, redoc_url=None, openapi_url=None)
sessions = SessionStore()

MAX_MESSAGE_CHARS = 2000
MAX_AUDIO_BYTES = config.MAX_AUDIO_MB * 1024 * 1024
MAX_AUDIO_SECONDS = 120


# ------------------------------------------------------------
# Sécurité : réseau local seulement + en-têtes de sécurité
# ------------------------------------------------------------
@app.middleware("http")
async def lan_only(request: Request, call_next):
    client = request.client.host if request.client else None
    if not ip_allowed(client):
        log.warning("Accès refusé (hors réseau autorisé) : %s", client)
        return JSONResponse({"detail": "Accès réservé au réseau de la maison"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; media-src 'self' blob: data:; img-src 'self' data:; "
        "style-src 'self'; script-src 'self'; connect-src 'self'"
    )
    return response


def require_session(request: Request) -> str:
    auth = request.headers.get("Authorization", "")
    token = auth.removeprefix("Bearer ").strip()
    if not sessions.valid(token):
        raise HTTPException(status_code=401, detail="Session expirée : entre ton NIP")
    return token


# ------------------------------------------------------------
# Modèles de requêtes
# ------------------------------------------------------------
class AuthRequest(BaseModel):
    pin: str = Field(min_length=4, max_length=8)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=MAX_MESSAGE_CHARS)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=8)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


# ------------------------------------------------------------
# Points d'accès
# ------------------------------------------------------------
@app.get("/health")
async def health():
    llm = await run_in_threadpool(backend.llm_ready)
    return {
        "status": "ok" if llm else "degrade",
        "mode": config.AGENT_MODE,
        "mock": config.TUTOR_MOCK,
        "llm": llm,
        "https": config.tls_enabled(),
    }


@app.post("/api/auth")
async def auth(body: AuthRequest, request: Request):
    client = request.client.host if request.client else "inconnu"
    if sessions.is_locked(client):
        raise HTTPException(status_code=429, detail="Trop d'essais : attends 5 minutes")
    if config.TUTOR_MOCK and not config.CHILD_PIN_HASH:
        ok = body.pin == "0000"  # NIP de démonstration en mode factice seulement
    else:
        ok = verify_pin(body.pin, config.CHILD_PIN_HASH)
    if not ok:
        sessions.record_failure(client)
        log.info("NIP incorrect depuis %s", client)
        raise HTTPException(status_code=401, detail="NIP incorrect")
    sessions.reset_failures(client)
    return {"token": sessions.create(), "expires_in": sessions.ttl}


@app.post("/api/logout")
async def logout(token: str = Depends(require_session)):
    sessions.revoke(token)
    return {"ok": True}


def _sse(data: dict, event: str | None = None) -> str:
    prefix = f"event: {event}\n" if event else ""
    return f"{prefix}data: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request, _: str = Depends(require_session)):
    """Réponse en continu : le texte s'affiche au fur et à mesure sur la tablette."""
    history = [m.model_dump() for m in body.history]
    messages, model = await run_in_threadpool(backend.prepare, body.message, history)
    client = request.client.host if request.client else ""

    async def events():
        started, parts = time.perf_counter(), []
        try:
            async for token in iterate_in_threadpool(backend.stream_reply(messages, model)):
                parts.append(token)
                yield _sse({"delta": token})
            yield _sse({"ok": True}, event="done")
        except Exception as e:
            log.exception("Erreur LLM")
            yield _sse({"detail": f"Le tuteur ne répond pas ({type(e).__name__})"}, event="error")
        finally:
            log_exchange("chat", body.message, "".join(parts), modele=model,
                         latence_ms=int((time.perf_counter() - started) * 1000), client=client)

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/voice")
async def voice(request: Request, audio: UploadFile = File(...),
                _: str = Depends(require_session)):
    """Audio de la tablette → whisper.cpp → agent → texte + audio Kokoro."""
    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Enregistrement trop long")
    if not data:
        raise HTTPException(status_code=400, detail="Audio vide")

    config.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    raw = config.AUDIO_CACHE_DIR / f"{uuid.uuid4().hex}.upload"
    raw.write_bytes(data)
    started = time.perf_counter()
    try:
        wav = await run_in_threadpool(ensure_wav_16k, raw)
        if wav_duration_seconds(wav) > MAX_AUDIO_SECONDS:
            raise HTTPException(status_code=413, detail="Enregistrement trop long")
        if not has_speech(wav):
            return {"transcript": "", "reply": "Je n'ai rien entendu. Tu peux répéter?",
                    "audio_b64": None}
        transcript = await run_in_threadpool(backend.transcribe, str(wav))
    except HTTPException:
        raise
    except Exception as e:
        log.exception("Erreur de transcription")
        raise HTTPException(status_code=502, detail=f"Transcription impossible ({type(e).__name__})")
    finally:
        for p in config.AUDIO_CACHE_DIR.glob(f"{raw.stem}*"):
            p.unlink(missing_ok=True)  # pas d'audio de l'enfant conservé

    if not transcript:
        return {"transcript": "", "reply": "Je n'ai pas bien compris. Tu peux répéter?",
                "audio_b64": None}

    def answer() -> str:
        messages, model = backend.prepare(transcript, [])
        return "".join(backend.stream_reply(messages, model)).strip()

    try:
        reply = await run_in_threadpool(answer)
    except Exception as e:
        log.exception("Erreur de l'agent")
        raise HTTPException(status_code=502, detail=f"Le tuteur ne répond pas ({type(e).__name__})")

    audio_b64 = None
    try:
        wav_bytes = await run_in_threadpool(backend.synthesize, reply)
        audio_b64 = base64.b64encode(wav_bytes).decode("ascii")
    except Exception:
        # Mode dégradé : la réponse écrite s'affiche même si Kokoro est indisponible
        log.exception("Synthèse vocale indisponible")

    log_exchange("voice", transcript, reply,
                 latence_ms=int((time.perf_counter() - started) * 1000),
                 client=request.client.host if request.client else "")
    return {"transcript": transcript, "reply": reply, "audio_b64": audio_b64}


@app.post("/api/tts")
async def tts(body: TTSRequest, _: str = Depends(require_session)):
    try:
        wav_bytes = await run_in_threadpool(backend.synthesize, body.text)
    except Exception as e:
        log.exception("Erreur de synthèse vocale")
        raise HTTPException(status_code=502, detail=f"Synthèse vocale impossible ({type(e).__name__})")
    return Response(content=wav_bytes, media_type="audio/wav")


# Client web statique (monté en dernier pour ne pas masquer l'API)
app.mount("/", StaticFiles(directory=config.WEB_DIR, html=True), name="web")


def main():
    import uvicorn

    config.validate_secrets(strict=not config.TUTOR_MOCK)
    kwargs = {}
    if config.tls_enabled():
        kwargs = {"ssl_certfile": str(config.TLS_CERT_FILE),
                  "ssl_keyfile": str(config.TLS_KEY_FILE)}
    scheme = "https" if kwargs else "http"
    print(f"🚀 Tuteur sur {scheme}://{config.SERVER_HOST}:{config.SERVER_PORT} "
          f"(mode {config.AGENT_MODE}{', factice' if config.TUTOR_MOCK else ''})")
    uvicorn.run(app, host=config.SERVER_HOST, port=config.SERVER_PORT,
                log_level=config.LOG_LEVEL.lower(), **kwargs)


if __name__ == "__main__":
    main()
