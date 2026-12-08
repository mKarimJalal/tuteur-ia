# ADR 004 — RAG LlamaIndex + ChromaDB sur le coffre Obsidian

- **Statut** : accepté
- **Date** : 2026-11

## Contexte
Les notes de cours sont dans un coffre Obsidian. Sur un serveur sans écran, Obsidian
n'est pas forcément ouvert, donc le plugin Local REST API n'est pas toujours disponible.

## Décision
- `index_vault.py` lit les fichiers Markdown **directement sur le disque**, découpe par
  titres et indexe dans **ChromaDB** avec des embeddings HuggingFace via LlamaIndex.
- Modèle d'embedding **multilingue** par défaut (les notes sont en français).
- ChromaDB embarqué (`chroma_db/`) hors Docker; serveur ChromaDB (service `chromadb`)
  dans Docker via `CHROMA_HOST`.
- Le plugin Local REST API devient **optionnel** (`USE_OBSIDIAN_API=1`), pour écrire
  seulement dans le dossier `Tuteur/`.
- Identifiants de passages basés sur le chemin relatif (plus de collision entre dossiers).

## Conséquences
- (+) Fonctionne sans Obsidian ouvert; le coffre peut être synchronisé sur le serveur.
- (−) Ré-indexer après de gros changements (`python index_vault.py --force`).
