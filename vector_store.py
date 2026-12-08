"""
Accès commun à ChromaDB et au modèle d'embedding (LlamaIndex + HuggingFace).
- Hors Docker : ChromaDB embarqué dans chroma_db/.
- Docker : serveur ChromaDB (service « chromadb ») si CHROMA_HOST est défini.
"""
from config import CHROMA_DIR, CHROMA_HOST, CHROMA_PORT, EMBEDDING_MODEL

COLLECTION_NAME = "obsidian_notes"

_client = None
_embed_model = None


def get_client():
    global _client
    if _client is None:
        import chromadb

        if CHROMA_HOST:
            _client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        else:
            _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return _client


def get_embed_model():
    global _embed_model
    if _embed_model is None:
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding

        # Modèle multilingue : les notes et les questions sont en français
        _embed_model = HuggingFaceEmbedding(model_name=EMBEDDING_MODEL)
    return _embed_model
