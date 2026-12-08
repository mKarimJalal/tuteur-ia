"""
Journal parental : chaque échange est ajouté en JSONL dans logs/.
Les fichiers restent sur le serveur et ne vont jamais dans Git.

Usage : python parent_log.py --last 20
"""
import argparse
import json
import threading
from datetime import datetime
from pathlib import Path

from config import LOGS_DIR

_lock = threading.Lock()


def journal_path(when: datetime | None = None) -> Path:
    when = when or datetime.now()
    return LOGS_DIR / f"journal_parental_{when:%Y-%m}.jsonl"


def log_exchange(kind: str, question: str, reply: str, **extra) -> None:
    """Ajoute un échange au journal parental du mois."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "type": kind,  # chat | voice
        "question": question,
        "reponse": reply,
        **extra,
    }
    line = json.dumps(entry, ensure_ascii=False)
    with _lock, journal_path().open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def read_last(n: int = 20) -> list[dict]:
    """Retourne les n derniers échanges, tous mois confondus."""
    entries: list[dict] = []
    for path in sorted(LOGS_DIR.glob("journal_parental_*.jsonl")):
        with path.open(encoding="utf-8") as f:
            entries.extend(json.loads(line) for line in f if line.strip())
    return entries[-n:]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lire le journal parental")
    parser.add_argument("--last", type=int, default=20)
    args = parser.parse_args()
    for e in read_last(args.last):
        print(f"\n[{e['ts']}] ({e['type']})")
        print(f"  Enfant : {e['question']}")
        print(f"  Tuteur : {e['reponse']}")
