"""
Routeur hybride local/cloud basé sur LiteLLM (Router + config.yaml).
Par défaut (AGENT_MODE=local), tout reste sur la machine : aucun repli cloud.
"""
import os
from string import Template
from typing import Iterator

import yaml

import config

# Mots-clés qui déclenchent le routage cloud (mode hybrid seulement)
CLOUD_KEYWORDS = [
    "analyse", "résume", "résumé", "traduction", "traduis",
    "document long", "complexe", "détaillé", "approfondi",
]

# Seuil de longueur pour déclencher le cloud (mode hybrid seulement)
CLOUD_LENGTH_THRESHOLD = 500

_router = None


def load_litellm_config(path=None) -> dict:
    """Lit config.yaml en remplaçant les ${VARIABLES} par celles de l'environnement."""
    path = path or (config.BASE_DIR / "config.yaml")
    env = {
        **os.environ,
        "LOCAL_MODEL": config.LOCAL_MODEL,
        "LLM_API_BASE": config.LLM_API_BASE,
        "LLM_TIMEOUT_SECONDS": str(config.LLM_TIMEOUT_SECONDS),
        "CLOUD_MODEL": config.CLOUD_MODEL,
    }
    raw = Template(path.read_text(encoding="utf-8")).safe_substitute(env)
    return yaml.safe_load(raw)


def get_router():
    """Construit le Router LiteLLM une seule fois."""
    global _router
    if _router is None:
        from litellm import Router

        cfg = load_litellm_config()
        settings = cfg.get("router_settings", {})
        model_list = cfg["model_list"]
        fallbacks = settings.get("fallbacks", [])
        if config.AGENT_MODE == "local":
            # Données de l'enfant : jamais de repli vers le cloud en mode local
            model_list = [m for m in model_list if m["model_name"] == "agent-local"]
            fallbacks = []
        _router = Router(
            model_list=model_list,
            fallbacks=fallbacks,
            num_retries=settings.get("num_retries", 2),
        )
    return _router


def route_query(query: str, context: str = "") -> str:
    """Décide quel modèle utiliser (nom logique de config.yaml)."""
    if config.AGENT_MODE == "local":
        return "agent-local"
    if config.AGENT_MODE == "cloud":
        return "agent-cloud"

    query_lower = query.lower()
    if any(kw in query_lower for kw in CLOUD_KEYWORDS):
        return "agent-cloud"
    if len(query) > CLOUD_LENGTH_THRESHOLD:
        return "agent-cloud"
    return "agent-local"


def get_response(messages: list[dict], model: str = "agent-local", stream: bool = False):
    """Appelle le LLM via le Router LiteLLM."""
    return get_router().completion(model=model, messages=messages, stream=stream)


def stream_text(messages: list[dict], model: str = "agent-local") -> Iterator[str]:
    """Générateur qui produit le texte de la réponse morceau par morceau."""
    for chunk in get_response(messages, model=model, stream=True):
        token = chunk.choices[0].delta.content or ""
        if token:
            yield token


if __name__ == "__main__":
    tests = ["Bonjour", "Analyse ce document et fais-moi un résumé détaillé", "x" * 600]
    for t in tests:
        print(f"Requête : {t[:50]}... → {route_query(t)} (mode {config.AGENT_MODE})")
