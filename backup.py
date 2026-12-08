"""
Sauvegarde et restauration hors Docker (ta machine actuelle ou systemd).
Archive : coffre Obsidian, journaux (dont le journal parental), chroma_db/,
config.yaml, prompts/ et .env.example. Exclus : modèles (retéléchargeables)
et .env (secrets : à garder dans un gestionnaire de mots de passe).
Une empreinte SHA-256 accompagne chaque archive.

Usage :
    python backup.py                          # nouvelle sauvegarde dans BACKUP_DIR
    python backup.py --dest /media/disque     # vers un disque externe
    python backup.py --list
    python backup.py --restore backup/sauvegarde_20261227_2100.tar.gz
"""
import argparse
import hashlib
import shutil
import sys
import tarfile
from datetime import datetime
from pathlib import Path

from config import BACKUP_DIR, BACKUP_KEEP, BASE_DIR, OBSIDIAN_VAULT_PATH

PROJECT_ITEMS = ["logs", "chroma_db", "config.yaml", "prompts", ".env.example"]
EXCLUDED_SUFFIXES = {".gguf", ".onnx", ".bin", ".safetensors"}
EXCLUDED_NAMES = {".env", "__pycache__", ".trash"}


def _filter(info: tarfile.TarInfo):
    name = Path(info.name)
    if name.name in EXCLUDED_NAMES or name.suffix in EXCLUDED_SUFFIXES:
        return None
    return info


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def create_backup(dest: Path = BACKUP_DIR, keep: int = BACKUP_KEEP) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"sauvegarde_{datetime.now():%Y%m%d_%H%M%S}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for item in PROJECT_ITEMS:
            path = BASE_DIR / item
            if path.exists():
                tar.add(path, arcname=f"projet/{item}", filter=_filter)
        vault = Path(OBSIDIAN_VAULT_PATH)
        if vault.exists() and vault.resolve() != BASE_DIR:
            tar.add(vault, arcname="coffre", filter=_filter)
        else:
            print("⚠️ Coffre Obsidian introuvable : non sauvegardé")
    (archive.parent / (archive.name + ".sha256")).write_text(f"{sha256(archive)}  {archive.name}\n")
    print(f"✅ Sauvegarde : {archive} ({archive.stat().st_size / 1e6:.1f} Mo)")

    # Rotation : on garde les N plus récentes
    archives = sorted(dest.glob("sauvegarde_*.tar.gz"))
    for old in archives[:-keep]:
        old.unlink()
        Path(str(old) + ".sha256").unlink(missing_ok=True)
        print(f"🗑️ Ancienne sauvegarde supprimée : {old.name}")
    return archive


def verify(archive: Path) -> bool:
    checksum_file = Path(str(archive) + ".sha256")
    if not checksum_file.exists():
        print("❌ Fichier d'empreinte .sha256 introuvable")
        return False
    expected = checksum_file.read_text().split()[0]
    ok = sha256(archive) == expected
    print("✅ Empreinte SHA-256 vérifiée" if ok else "❌ Empreinte différente : archive corrompue")
    return ok


def restore(archive: Path, assume_yes: bool = False) -> None:
    if not verify(archive):
        sys.exit(1)
    print(f"⚠️ La restauration remplace logs/, chroma_db/, prompts/, config.yaml "
          f"et le coffre ({OBSIDIAN_VAULT_PATH}).")
    if not assume_yes and input("Tape OUI pour continuer : ").strip() != "OUI":
        print("Restauration annulée.")
        return
    staging = BACKUP_DIR / "_restauration"
    shutil.rmtree(staging, ignore_errors=True)
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(staging, filter="data")  # filtre de sécurité (Python 3.12+)
    for item in (staging / "projet").iterdir():
        target = BASE_DIR / item.name
        if target.is_dir():
            shutil.rmtree(target)
        shutil.move(str(item), str(target))
    if (staging / "coffre").exists():
        vault = Path(OBSIDIAN_VAULT_PATH)
        if vault.exists():
            shutil.rmtree(vault)
        shutil.move(str(staging / "coffre"), str(vault))
    shutil.rmtree(staging, ignore_errors=True)
    print("✅ Restauration terminée. Recrée .env à partir de .env.example et de tes secrets.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sauvegarder ou restaurer le tuteur")
    parser.add_argument("--dest", type=Path, default=BACKUP_DIR)
    parser.add_argument("--keep", type=int, default=BACKUP_KEEP)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--yes", action="store_true", help="Sans confirmation (scripts)")
    args = parser.parse_args()

    if args.list:
        for a in sorted(args.dest.glob("sauvegarde_*.tar.gz")):
            print(f"{a.name}  {a.stat().st_size / 1e6:.1f} Mo")
    elif args.restore:
        restore(args.restore, assume_yes=args.yes)
    else:
        create_backup(args.dest, args.keep)
