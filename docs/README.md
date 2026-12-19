# Tuteur IA (client-serveur) — Documentation

> **Stack** : FastAPI + client web tablette · Phi-4 (LM Studio) · LiteLLM · LangGraph ·
> LlamaIndex + ChromaDB · Obsidian · whisper.cpp · Kokoro
> **Version** : 2.0 (réseau local)

## 📁 Structure

```
docs/
├── README.md        ← Vous êtes ici
├── runbook.md       ← Opérations courantes, sécurité réseau, dépannage
├── SETUP_GUIDE.md   ← Installation : étape A (machine actuelle) puis B (serveur dédié)
└── ADR/             ← Architecture Decision Records
    ├── 001-client-serveur-lan-tablette.md
    ├── 002-phi4-lm-studio-litellm.md
    ├── 003-whisper-kokoro-cote-serveur.md
    ├── 004-rag-chromadb-obsidian.md
    ├── 005-securite-enfant.md
    └── 006-orchestration-langgraph.md
```

## 🚀 Démarrage rapide

1. `SETUP_GUIDE.md` pour l'installation
2. `runbook.md` pour les opérations quotidiennes
3. `ADR/` pour comprendre les choix techniques
