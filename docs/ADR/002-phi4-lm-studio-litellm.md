# ADR 002 — Phi-4 local via LM Studio, routé par LiteLLM, repli cloud désactivé par défaut

- **Statut** : accepté
- **Date** : 2026-11

## Contexte
Phi-4 servi par LM Studio (API compatible OpenAI sur le port 1234) donnait de bons
résultats dans la première version. Les questions viennent d'un enfant.

## Décision
- LLM principal : Phi-4 dans LM Studio, `LLM_API_BASE=http://localhost:1234/v1`.
- **LiteLLM Router** construit depuis `config.yaml` (le fichier est réellement chargé,
  ce qui n'était pas le cas dans la première version).
- `AGENT_MODE=local` par défaut : le repli vers le cloud (Claude Haiku ou OpenAI) est
  retiré du routeur. **Les données de l'enfant restent sur la machine par défaut.**
- Modes `hybrid` et `cloud` conservés pour des essais, avec un avertissement au démarrage.
- LM Studio n'écoute que sur 127.0.0.1 (« Serve on Local Network » désactivé).

## Conséquences
- (+) Vie privée et coût nul à l'usage.
- (−) La qualité dépend du matériel (ADR sur le choix du serveur dédié à venir).
- Docker : un conteneur ne joint pas un service lié à 127.0.0.1 de l'hôte. Si le tuteur
  était un jour conteneurisé, LM Studio devrait écouter sur une interface joignable par
  le réseau Docker et le pare-feu devrait bloquer le port 1234 depuis le réseau local.
