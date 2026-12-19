# ADR 003 — whisper.cpp et Kokoro côté serveur

- **Statut** : accepté
- **Date** : 2026-11

## Contexte
La tablette doit rester un client léger. La reconnaissance vocale du navigateur dépend du
fournisseur et peut envoyer l'audio vers le cloud.

## Décision
- La tablette enregistre (MediaRecorder) et convertit en **WAV 16 kHz mono** avant l'envoi;
  le serveur reconvertit avec ffmpeg au besoin.
- Transcription par **whisper.cpp** : binaire `build/bin/whisper-cli` en développement,
  ou `whisper-server` en HTTP (`/inference`) via `WHISPER_SERVER_URL`, si l'on préfère un
  serveur Whisper séparé.
- Détection de parole **webrtcvad** avant Whisper pour éviter de transcrire un silence.
  Silero VAD (torch) retiré : trop lourd pour ce besoin.
- Synthèse vocale **Kokoro** (kokoro-onnx, voix française `ff_siwis`) : le serveur renvoie
  un WAV, la tablette le joue.
- L'audio de l'enfant est supprimé dès la transcription.

## Conséquences
- (+) Aucune donnée vocale ne quitte la maison.
- (−) Charge CPU/GPU sur le serveur; modèle Whisper `small` par défaut.
