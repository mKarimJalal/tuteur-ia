"""
Nettoyage des fichiers temporaires.
- audio_cache/ : supprimé après AUDIO_RETENTION_DAYS (défaut 1 jour);
- journal parental : conservé PARENT_LOG_RETENTION_DAYS (défaut 180 jours);
- autres journaux techniques de logs/ : 30 jours.
"""
import argparse
from datetime import datetime, timedelta

from config import AUDIO_CACHE_DIR, AUDIO_RETENTION_DAYS, LOGS_DIR, PARENT_LOG_RETENTION_DAYS


def _purge(directory, days: float, pattern: str = "*", dry_run: bool = False) -> int:
    if not directory.exists():
        return 0
    cutoff = datetime.now() - timedelta(days=days)
    count = 0
    for file in directory.glob(pattern):
        if file.is_file() and datetime.fromtimestamp(file.stat().st_mtime) < cutoff:
            if not dry_run:
                file.unlink()
            count += 1
            print(f"🗑️ {'(simulation) ' if dry_run else ''}Supprimé : {file.name}")
    return count


def cleanup(audio_days: float = AUDIO_RETENTION_DAYS, dry_run: bool = False):
    count = _purge(AUDIO_CACHE_DIR, audio_days, dry_run=dry_run)
    count += _purge(LOGS_DIR, PARENT_LOG_RETENTION_DAYS, "journal_parental_*.jsonl", dry_run)
    count += _purge(LOGS_DIR, 30, "*.csv", dry_run)
    print(f"✅ {count} fichiers {'à supprimer' if dry_run else 'supprimés'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nettoyer les fichiers temporaires")
    parser.add_argument("--audio-days", type=float, default=AUDIO_RETENTION_DAYS)
    parser.add_argument("--dry-run", action="store_true", help="Afficher sans supprimer")
    args = parser.parse_args()
    cleanup(audio_days=args.audio_days, dry_run=args.dry_run)
