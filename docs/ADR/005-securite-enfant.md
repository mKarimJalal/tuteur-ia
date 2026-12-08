# ADR 005 — Sécurité pour un enfant : réseau local, HTTPS, NIP, journal parental

- **Statut** : accepté
- **Date** : 2026-11

## Contexte
Le tuteur est utilisé par un enfant sur le réseau de la maison.

## Décision
- **Réseau local seulement** : aucune redirection de port, UPnP désactivé, filtrage des
  adresses (`ALLOWED_NETWORKS`) dans le serveur, pare-feu limité au port de l'API.
- **HTTPS local** avec mkcert : obligatoire pour le micro dans le navigateur.
- **NIP** haché (PBKDF2-SHA256) dans `.env`, session à durée limitée, blocage de
  5 minutes après 5 essais ratés.
- **Journal parental** JSONL dans `logs/`, consultable par le parent, conservation
  configurable; jamais dans Git.
- LM Studio, Obsidian, whisper-server et ChromaDB ne sont jamais joignables depuis la tablette.
- Prompt socratique : pas de réponse finale, langage adapté à l'âge, renvoi vers un adulte
  en cas de détresse, aucune demande d'information personnelle.
- Accès à distance : **optionnel**, seulement par Tailscale (réseau privé).
- `AGENT_MODE=local` par défaut (ADR 002).

## Conséquences
- (+) Surface d'attaque réduite au port de l'API sur le réseau local.
- (−) Le NIP protège contre l'usage accidentel, pas contre un attaquant déjà sur le réseau.
- (−) Le prompt réduit les réponses toutes faites sans les rendre impossibles : le journal
  parental sert à vérifier.
