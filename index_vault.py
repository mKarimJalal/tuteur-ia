"""
Indexation du coffre Obsidian dans ChromaDB.
Le coffre est lu directement sur le disque : Obsidian n'a pas besoin d'être ouvert
(pratique sur le serveur dédié sans écran).
"""
import argparse
import re
from pathlib import Path

from config import OBSIDIAN_VAULT_PATH
from vector_store import COLLECTION_NAME, get_client, get_embed_model

CHUNK_SIZE = 1000
IGNORED_DIRS = {".obsidian", ".trash", ".git"}


def split_markdown(content: str, size: int = CHUNK_SIZE) -> list[str]:
    """Découpe par titres Markdown, puis par taille maximale."""
    sections = re.split(r"(?m)^(?=#{1,6} )", content)
    chunks: list[str] = []
    for section in sections:
        section = section.strip()
        while len(section) > size:
            cut = section.rfind("\n", 0, size)
            cut = cut if cut > size // 2 else size
            chunks.append(section[:cut].strip())
            section = section[cut:].strip()
        if section:
            chunks.append(section)
    return chunks


def index_vault(vault_path: str | None = None, force: bool = False):
    """
    Indexe tous les fichiers Markdown du coffre Obsidian.

    Args:
        vault_path: Chemin du coffre (défaut : depuis .env)
        force: Si True, supprime et recrée la collection
    """
    vault = Path(vault_path or OBSIDIAN_VAULT_PATH)
    if not vault.exists():
        raise FileNotFoundError(f"Coffre introuvable : {vault}")

    print(f"📚 Indexation du coffre : {vault}")
    client = get_client()

    if force:
        try:
            client.delete_collection(COLLECTION_NAME)
            print("🗑️ Ancienne collection supprimée")
        except Exception:
            pass

    collection = client.get_or_create_collection(COLLECTION_NAME)
    print("🔄 Chargement du modèle d'embedding...")
    embed_model = get_embed_model()

    md_files = [p for p in vault.rglob("*.md")
                if not IGNORED_DIRS.intersection(p.relative_to(vault).parts)]
    print(f"📄 {len(md_files)} fichiers Markdown trouvés")

    count = 0
    for md_file in md_files:
        rel = str(md_file.relative_to(vault))
        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception as e:
            print(f"⚠️ Erreur lecture {rel} : {e}")
            continue

        for i, chunk in enumerate(split_markdown(content)):
            try:
                collection.upsert(
                    # Chemin relatif dans l'identifiant : pas de collision entre dossiers
                    ids=[f"{rel}::chunk_{i}"],
                    embeddings=[embed_model.get_text_embedding(chunk)],
                    documents=[chunk],
                    metadatas=[{"source": rel, "chunk": i}],
                )
                count += 1
            except Exception as e:
                print(f"⚠️ Erreur embedding {rel}[{i}] : {e}")

    print(f"✅ {count} passages indexés dans ChromaDB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Indexer le coffre Obsidian")
    parser.add_argument("--vault", help="Chemin du coffre")
    parser.add_argument("--force", action="store_true",
                        help="Supprimer et recréer la collection")
    args = parser.parse_args()
    index_vault(vault_path=args.vault, force=args.force)
