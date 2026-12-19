# Hibou : tuteur IA pour les devoirs (version client-serveur)

[![CI](https://github.com/mKarimJalal/tuteur-ia/actions/workflows/ci.yml/badge.svg)](https://github.com/mKarimJalal/tuteur-ia/actions/workflows/ci.yml)

Un agent d'aide aux devoirs qui **guide l'enfant à réfléchir sans donner les réponses**.
Le serveur tourne sur une machine du réseau de la maison; l'enfant l'utilise depuis
le navigateur de sa tablette (aucun magasin d'applications).

<p align="center">
  <img src="docs/assets/hibou-nip.png" width="30%" alt="Écran du NIP de Hibou">
  <img src="docs/assets/hibou-dialogue-fractions.png" width="30%" alt="Dialogue fictif : Hibou guide un élève sur une addition de fractions sans donner la réponse">
  <img src="docs/assets/hibou-dialogue-grammaire.png" width="30%" alt="Dialogue fictif : Hibou guide un élève sur l'accord du participe passé">
</p>

> Les dialogues des captures sont **inventés** pour la démonstration : aucune donnée réelle d'enfant.

## Pourquoi ce projet

Beaucoup d'outils d'IA répondent à la place de l'enfant : le devoir est fait, mais rien
n'est appris. Hibou fait l'inverse. Il pose des questions, donne **un seul indice à la
fois** et laisse l'enfant faire chaque étape, même quand celui-ci réclame « juste la
réponse ».

Deuxième principe : **la vie privée**. Le modèle de langage (Phi-4), la transcription
(whisper.cpp), la voix (Kokoro) et la recherche dans les notes de cours (RAG sur le coffre
Obsidian) tournent sur une machine de la maison. Par défaut, aucune question, aucun
enregistrement vocal et aucune note de l'enfant ne part vers un service en ligne, et le
serveur n'est joignable que depuis le réseau local.

## En bref

| | |
|---|---|
| 🦉 **Pédagogie** | Prompt socratique : reformuler, un indice à la fois, faire vérifier |
| 🔒 **Vie privée** | LLM local (LM Studio + Phi-4), `AGENT_MODE=local` par défaut, réseau local seulement |
| 🎙️ **Voix** | Push-to-talk sur la tablette, whisper.cpp et Kokoro côté serveur |
| 📚 **RAG** | Notes de cours Obsidian indexées avec LlamaIndex + ChromaDB |
| 🧭 **Orchestration** | Graphe LangGraph : routeur → RAG → prompt → LLM |
| 👪 **Suivi parental** | Journal des échanges consultable par le parent, sur le serveur |
| ✅ **Qualité** | Tests `pytest` en CI et évaluation pédagogique « ne pas donner la réponse » |

## Architecture

```mermaid
flowchart TB
    subgraph tablet["Tablette (Navigateur, HTTPS)"]
        nip["NIP"]
        texte["Texte"]
        pushTalk["Micro push-to-talk"]
        audioLecture["Lecture audio"]
    end

    subgraph server["Serveur maison"]
        fastapi["server.py<br/>(FastAPI, port 8443)"]
        orchestrator["agents/orchestrator.py<br/>(LangGraph)"]
        router["router.py<br/>(LiteLLM)"]
        retrieve["retrieve.py<br/>(LlamaIndex + ChromaDB)"]
        transcribe["transcribe.py<br/>(whisper.cpp)"]
        speak["speak.py<br/>(Kokoro)"]
        logs["logs/journal_parental_*.jsonl"]
        lmStudio["LM Studio<br/>Phi-4<br/>127.0.0.1:1234"]
    end

    nip -->|HTTPS réseau local| fastapi
    texte -->|HTTPS réseau local| fastapi
    pushTalk -->|HTTPS réseau local| fastapi

    fastapi -->|texte en continu| audioLecture
    fastapi --> orchestrator
    orchestrator --> retrieve
    orchestrator --> transcribe
    orchestrator --> speak
    orchestrator --> router
    router --> lmStudio
    orchestrator --> logs

    style tablet fill:#f0f9ff,stroke:#38bdf8,color:#0c4a6e
    style server fill:#f0fdf4,stroke:#4ade80,color:#14532d

    classDef component fill:#fef2f2,stroke:#f87171,color:#1e293b
    classDef external fill:#fff7ed,stroke:#fb923c,color:#1e293b

    class fastapi,orchestrator,router,retrieve,transcribe,speak,logs component
    class lmStudio external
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

## Tests et évaluation pédagogique

```bash
pip install -r requirements-dev.txt
pytest tests                                   # tests unitaires, API et évaluation hors ligne
TUTOR_MOCK=0 pytest tests -m live_llm -s            # évaluation avec le LLM local (LM Studio démarré)
```

La suite d'évaluation (`tests/evals/`) contient 20 questions en français (maths,
français, sciences, histoire, demandes « donne-moi juste la réponse » et tentatives
d'injection de prompt).

- **Hors ligne (CI)** : vérifie que le prompt système garde ses garde-fous, que le jeu de
  questions est complet, et qu'un détecteur de fuite repère les réponses qui donnent le
  résultat final tout en acceptant les réponses socratiques.
- **Avec le LLM local** (`-m live_llm`) : pose les mêmes 20 questions au modèle servi par
  LM Studio, passe chaque réponse au détecteur et affiche un score. Ces tests sont ignorés
  par défaut; ils demandent les dépendances complètes (`pip install -r requirements.txt`).

## Décisions d'architecture (ADR)

Les choix techniques sont documentés dans [`docs/ADR/`](docs/ADR/) :

- [ADR 001 — Architecture client-serveur sur le réseau local, client web sur tablette](docs/ADR/001-client-serveur-lan-tablette.md)
- [ADR 002 — Phi-4 local via LM Studio, routé par LiteLLM, repli cloud désactivé par défaut](docs/ADR/002-phi4-lm-studio-litellm.md)
- [ADR 003 — whisper.cpp et Kokoro côté serveur](docs/ADR/003-whisper-kokoro-cote-serveur.md)
- [ADR 004 — RAG LlamaIndex + ChromaDB sur le coffre Obsidian](docs/ADR/004-rag-chromadb-obsidian.md)
- [ADR 005 — Sécurité pour un enfant : réseau local, HTTPS, NIP, journal parental](docs/ADR/005-securite-enfant.md)
- [ADR 006 — Orchestration avec LangGraph malgré un flux encore linéaire](docs/ADR/006-orchestration-langgraph.md)

## Documentation

- [`docs/SETUP_GUIDE.md`](docs/SETUP_GUIDE.md) : installation en deux étapes (machine actuelle, puis serveur dédié)
- [`docs/runbook.md`](docs/runbook.md) : opérations courantes, HTTPS, pare-feu, sauvegardes, dépannage
- [`docs/README.md`](docs/README.md) : sommaire de la documentation
- [`deploy/`](deploy/) : service systemd et sauvegarde hebdomadaire pour le serveur dédié

## Règles à ne jamais oublier

- Aucune redirection de port sur le routeur; LM Studio et Obsidian restent sur 127.0.0.1.
- `.env`, `certs/`, `logs/`, `chroma_db/`, `backup/` ne vont jamais dans Git.
- Pas de vraies données de l'enfant dans le dépôt ou les démos.

## Licence

Ce projet est publié sous licence [MIT](LICENSE).
