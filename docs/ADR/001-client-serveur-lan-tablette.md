# ADR 001 — Architecture client-serveur sur le réseau local, client web sur tablette

- **Statut** : accepté
- **Date** : 2026-11

## Contexte
La première version tournait sur un seul ordinateur (micro, haut-parleurs, icône systray,
raccourci clavier). Cet ordinateur a été endommagé : le travail local est perdu. L'enfant
utilise une tablette; le tuteur doit tourner sur une machine de la maison, d'abord la
machine actuelle, puis un serveur dédié.

## Décision
- Serveur Python **FastAPI** (`server.py`) sur le réseau local : `/health`, `/api/auth`,
  `/api/chat` (réponse en continu, Server-Sent Events), `/api/voice`, `/api/tts`.
- Client **web/PWA** servi par le même serveur (`web/`) : NIP, texte, push-to-talk
  (MediaRecorder), lecture audio. Aucun magasin d'applications.
- Le traitement (LLM, transcription, voix, RAG) reste entièrement sur le serveur.
- Retrait de systray, hotkey et de l'enregistrement/lecture locale (sounddevice).

## Conséquences
- (+) Une seule base de code pour la tablette, le téléphone ou un portable.
- (+) Migration simple vers le serveur dédié (git clone + sauvegarde).
- (−) HTTPS obligatoire sur le réseau local pour le micro (mkcert, ADR 005).
- (−) Le serveur doit rester allumé et joignable.
