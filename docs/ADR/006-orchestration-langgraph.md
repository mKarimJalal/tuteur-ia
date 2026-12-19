# ADR 006 — Orchestration avec LangGraph malgré un flux encore linéaire

- **Statut** : accepté
- **Date** : 2026-12

## Contexte
Le graphe de `agents/orchestrator.py` est aujourd'hui une chaîne linéaire :
routeur → RAG → préparation du prompt → LLM. Pour un tel flux, une simple suite
d'appels de fonctions suffirait, et LangGraph peut sembler surdimensionné.
La question se pose donc : pourquoi garder un orchestrateur de graphe?

Deux usages cohabitent déjà :
- le serveur web appelle `prepare()` (graphe **sans** le nœud LLM) puis diffuse la
  réponse du LLM **en continu** (Server-Sent Events), ce qu'un nœud LLM « tout d'un coup »
  ne permet pas;
- la ligne de commande et les tests appellent `run_orchestrator()`, qui exécute le
  graphe complet, nœud LLM compris.

## Décision
Conserver LangGraph comme orchestrateur, avec un état explicite (`AgentState` :
question, historique, route, contexte RAG, messages, réponse) et un nœud par
responsabilité.

Raisons :
- **État explicite et traçable** : chaque étape lit et écrit des champs nommés. On peut
  journaliser, pour le parent, quelle route a été choisie et quels passages du coffre
  Obsidian ont servi à formuler un indice.
- **Boucles pédagogiques prévues** : un tuteur socratique a vocation à enchaîner
  plusieurs tours (reformuler, donner un indice, vérifier la réponse proposée par
  l'enfant). Des arêtes conditionnelles permettent d'ajouter ces boucles sans réécrire
  le flux.
- **Garde-fous en sortie** : la règle centrale du projet est de ne jamais donner la
  réponse finale. Un nœud de vérification après le LLM, relié à la suite d'évaluation
  pédagogique (`tests/evals/`), pourra détecter une réponse divulguée et relancer la
  génération avec une consigne plus stricte.
- **Outils (skills)** : si le tuteur doit un jour appeler des outils, par exemple une
  recherche ciblée dans les notes, un nœud d'appel d'outils s'insère naturellement
  dans le graphe.
- **Parent dans la boucle** : une interruption (human-in-the-loop) permettrait de
  demander l'avis du parent avant certaines actions, comme écrire une note.
- **Observabilité** : chaque nœud est un point de mesure de latence, utile pour le
  suivi des performances (`monitor.py`).

## Alternatives considérées
- **Suite d'appels de fonctions** : plus simple et suffisante pour le flux actuel.
  Écartée pour l'instant, car les évolutions ci-dessus (conditions, boucles,
  interruptions) obligeraient à réintroduire une machine à états maison.
- **Chaînes LCEL (LangChain)** : adaptées aux pipelines linéaires, moins aux branches,
  boucles et interruptions.
- **Cadriciel d'agents avec appel d'outils autonome** : laisserait le modèle décider
  seul des étapes, ce qui rend le comportement pédagogique moins prévisible avec un
  petit modèle local.

## Conséquences
- (+) Chaque responsabilité est isolée et testable; les évolutions prévues
  s'ajoutent par des nœuds et des arêtes.
- (+) Le même graphe sert le streaming (serveur) et la réponse complète (CLI, tests).
- (−) Dépendance et vocabulaire supplémentaires pour un flux qui, aujourd'hui, reste
  linéaire.
- (−) Tant que les boucles et garde-fous ne sont pas branchés, le gain par rapport à
  des fonctions reste surtout structurel. Si aucune de ces évolutions n'est retenue,
  revenir à une simple suite d'appels serait raisonnable.
