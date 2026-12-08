"""
Configuration centrale du tuteur (serveur réseau local).
Charge les variables d'environnement et valide la configuration.
"""
import ipaddress
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Charger le .env (sans écraser les variables déjà définies, ex. Docker/systemd)
load_dotenv(BASE_DIR / ".env", override=False)


def _bool(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "oui", "yes"}


def _path(name: str, default: str) -> Path:
    """Chemin relatif au projet sauf s'il est absolu."""
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else BASE_DIR / p


# Mode de fonctionnement
AGENT_MODE = os.getenv("AGENT_MODE", "local")  # local | hybrid | cloud
TUTOR_MOCK = _bool("TUTOR_MOCK")

# Serveur web
SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8443"))
TLS_CERT_FILE = _path("TLS_CERT_FILE", "certs/tuteur.pem")
TLS_KEY_FILE = _path("TLS_KEY_FILE", "certs/tuteur-key.pem")
ALLOWED_NETWORKS = [
    ipaddress.ip_network(n.strip(), strict=False)
    for n in os.getenv(
        "ALLOWED_NETWORKS",
        "127.0.0.0/8,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,::1/128",
    ).split(",")
    if n.strip()
]

# Accès de l'enfant
CHILD_PIN_HASH = os.getenv("CHILD_PIN_HASH", "")
SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "90"))
CHILD_AGE = os.getenv("CHILD_AGE", "10")
CHILD_GRADE = os.getenv("CHILD_GRADE", "primaire")

# LLM local (LM Studio) et cloud
LLM_API_BASE = os.getenv("LLM_API_BASE", "http://localhost:1234/v1")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "phi-4")
LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))
CLOUD_MODEL = os.getenv("CLOUD_MODEL", "anthropic/claude-3-5-haiku-latest")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Obsidian
OBSIDIAN_VAULT_PATH = os.getenv("OBSIDIAN_VAULT_PATH", ".")
USE_OBSIDIAN_API = _bool("USE_OBSIDIAN_API")
OBSIDIAN_API_KEY = os.getenv("OBSIDIAN_API_KEY")
OBSIDIAN_HOST = os.getenv("OBSIDIAN_HOST", "127.0.0.1")
OBSIDIAN_PORT = int(os.getenv("OBSIDIAN_PORT", "27124"))
OBSIDIAN_WRITE_FOLDER = os.getenv("OBSIDIAN_WRITE_FOLDER", "Tuteur").strip("/")

# Audio
WHISPER_BIN = _path("WHISPER_BIN", "whisper.cpp/build/bin/whisper-cli")
WHISPER_MODEL = _path("WHISPER_MODEL", "whisper.cpp/models/ggml-small.bin")
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "fr")
# Si défini (Docker), on appelle whisper-server en HTTP au lieu du binaire local
WHISPER_SERVER_URL = os.getenv("WHISPER_SERVER_URL", "").rstrip("/")
KOKORO_MODEL = _path("KOKORO_MODEL", "models/kokoro/kokoro-v1.0.onnx")
KOKORO_VOICES = _path("KOKORO_VOICES", "models/kokoro/voices-v1.0.bin")
KOKORO_VOICE = os.getenv("KOKORO_VOICE", "ff_siwis")
KOKORO_LANG = os.getenv("KOKORO_LANG", "fr-fr")
MAX_AUDIO_MB = int(os.getenv("MAX_AUDIO_MB", "10"))

# RAG : ChromaDB embarqué (défaut) ou serveur ChromaDB (Docker) si CHROMA_HOST est défini
CHROMA_HOST = os.getenv("CHROMA_HOST", "")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

# Journaux et sauvegardes
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
PARENT_LOG_RETENTION_DAYS = int(os.getenv("PARENT_LOG_RETENTION_DAYS", "180"))
AUDIO_RETENTION_DAYS = float(os.getenv("AUDIO_RETENTION_DAYS", "1"))
BACKUP_DIR = _path("BACKUP_DIR", "backup")
BACKUP_KEEP = int(os.getenv("BACKUP_KEEP", "8"))

# Chemins
PROMPTS_DIR = BASE_DIR / "prompts"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"
CHROMA_DIR = BASE_DIR / "chroma_db"
AUDIO_CACHE_DIR = BASE_DIR / "audio_cache"
WEB_DIR = BASE_DIR / "web"


def tls_enabled() -> bool:
    return TLS_CERT_FILE.exists() and TLS_KEY_FILE.exists()


def validate_secrets(strict: bool = True) -> list[str]:
    """Valide la configuration. Retourne la liste des avertissements."""
    errors: list[str] = []
    warnings: list[str] = []

    if AGENT_MODE not in {"local", "hybrid", "cloud"}:
        errors.append(f"AGENT_MODE invalide : {AGENT_MODE}")

    if AGENT_MODE in {"hybrid", "cloud"}:
        warnings.append(
            "Mode hybrid/cloud : des questions de l'enfant peuvent quitter la maison."
        )
        if not ANTHROPIC_API_KEY and not OPENAI_API_KEY:
            errors.append(
                "Mode hybride/cloud activé mais aucune clé API configurée. "
                "Renseignez ANTHROPIC_API_KEY ou OPENAI_API_KEY dans .env"
            )

    if not CHILD_PIN_HASH and not TUTOR_MOCK:
        errors.append("CHILD_PIN_HASH manquant : lancez python hash_pin.py")

    if USE_OBSIDIAN_API and not OBSIDIAN_API_KEY:
        errors.append("USE_OBSIDIAN_API=1 mais OBSIDIAN_API_KEY est vide")

    if SERVER_HOST not in {"127.0.0.1", "localhost"} and not tls_enabled():
        warnings.append(
            "HTTPS inactif : la tablette ne pourra pas utiliser le micro "
            "(voir docs/runbook.md, section mkcert)."
        )

    if "localhost" not in LLM_API_BASE and "127.0.0.1" not in LLM_API_BASE:
        warnings.append(
            f"LLM_API_BASE={LLM_API_BASE} n'est pas sur localhost : "
            "LM Studio ne doit pas être exposé sur le réseau."
        )

    for w in warnings:
        print(f"⚠️ {w}")
    if errors:
        for e in errors:
            print(f"❌ {e}")
        if strict:
            raise SystemExit(1)
    else:
        print("✅ Configuration valide")
    return warnings


if __name__ == "__main__":
    validate_secrets()
