"""
Retrieval RAG depuis ChromaDB (notes Obsidian indexées).
"""
from vector_store import COLLECTION_NAME, get_client, get_embed_model


def retrieve_from_vault(query: str, top_k: int = 3) -> list:
    """
    Récupère les passages les plus pertinents pour une requête.

    Args:
        query: Requête en langage naturel
        top_k: Nombre de passages à retourner
    """
    client = get_client()
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception:
        print("⚠️ Aucune collection trouvée. Lancez d'abord index_vault.py")
        return []

    query_embedding = get_embed_model().get_text_embedding(query)
    results = collection.query(query_embeddings=[query_embedding], n_results=top_k)
    return results["documents"][0] if results.get("documents") else []


if __name__ == "__main__":
    for i, chunk in enumerate(retrieve_from_vault("Comment additionner des fractions ?")):
        print(f"\n--- Passage {i+1} ---")
        print(chunk[:200] + "...")
