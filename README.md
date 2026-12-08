# Hibou : tuteur IA pour les devoirs (version client-serveur)

Un agent d'aide aux devoirs qui **guide l'enfant à réfléchir sans donner les réponses**.
Le serveur tourne sur une machine du réseau de la maison; l'enfant l'utilise depuis
le navigateur de sa tablette (aucun magasin d'applications).

```
Tablette (navigateur, HTTPS)                Serveur maison
┌──────────────────────┐   réseau local   ┌───────────────────────────────────────┐
│ web/ : NIP, texte,   │ ───────────────▶ │ server.py (FastAPI, port 8443)        │
│ micro push-to-talk,  │ ◀─────────────── │  ├─ agents/orchestrator.py (LangGraph)│
│ lecture audio        │  texte en continu│  ├─ router.py (LiteLLM) ─▶ LM Studio  │
└──────────────────────┘                  │  │      Phi-4, 127.0.0.1:1234       │
                                          │  ├─ retrieve.py (LlamaIndex+ChromaDB) │
                                          │  ├─ transcribe.py (whisper.cpp)       │
                                          │  ├─ speak.py (Kokoro)                 │
                                          │  └─ logs/journal_parental_*.jsonl     │
                                          └───────────────────────────────────────┘
```

## Démarrage rapide (machine de développement)

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # puis : python hash_pin.py → CHILD_PIN_HASH
python config.py              # vérifie la configuration
python server.py              # https://<ip-du-serveur>:8443 sur la tablette
```

Essai sans modèles : `TUTOR_MOCK=1 python server.py` (NIP de démonstration `0000`
si `CHILD_PIN_HASH` est vide).

## Documentation

- `docs/SETUP_GUIDE.md` : installation en deux étapes (machine actuelle, puis serveur dédié)
- `docs/runbook.md` : opérations courantes, HTTPS, pare-feu, sauvegardes, dépannage
- `docs/ADR/` : décisions d'architecture
- Docker : `python add_docker_reseau.py <dossier_du_projet>` ajoute Dockerfile, docker-compose.yml, Makefile et scripts

## Règles à ne jamais oublier

- Aucune redirection de port sur le routeur; LM Studio et Obsidian restent sur 127.0.0.1.
- `.env`, `certs/`, `logs/`, `chroma_db/`, `backup/` ne vont jamais dans Git.
- Pas de vraies données de l'enfant dans le dépôt ou les démos.
