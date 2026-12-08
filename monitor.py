"""
Monitoring des ressources du serveur (RAM, CPU, disque).
Utile pour valider la machine avant l'achat du serveur dédié.
"""
import argparse
import time
from datetime import datetime

import psutil

from config import LOGS_DIR


def get_stats():
    """Récupère les statistiques système."""
    mem = psutil.virtual_memory()
    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "ram_percent": mem.percent,
        "ram_used_gb": round(mem.used / (1024**3), 2),
        "ram_total_gb": round(mem.total / (1024**3), 2),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "disk_percent": psutil.disk_usage("/").percent,
    }


def print_stats(stats):
    print(f"📊 RAM : {stats['ram_used_gb']} / {stats['ram_total_gb']} Go ({stats['ram_percent']}%)")
    print(f"📊 CPU : {stats['cpu_percent']}%")
    print(f"📊 Disque : {stats['disk_percent']}%")


def monitor_loop(interval=60, log_file=None):
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / log_file if log_file else None
    if log_path and not log_path.exists():
        log_path.write_text("timestamp,ram_percent,ram_used_gb,cpu_percent,disk_percent\n")

    print(f"🔄 Monitoring toutes les {interval}s (Ctrl+C pour arrêter)")
    try:
        while True:
            stats = get_stats()
            print_stats(stats)
            if stats["ram_percent"] > 90:
                print("⚠️ ALERTE : RAM > 90%")
            if stats["cpu_percent"] > 90:
                print("⚠️ ALERTE : CPU > 90%")
            if stats["disk_percent"] > 90:
                print("⚠️ ALERTE : disque > 90%")
            if log_path:
                with log_path.open("a") as f:
                    f.write(f"{stats['timestamp']},{stats['ram_percent']},"
                            f"{stats['ram_used_gb']},{stats['cpu_percent']},"
                            f"{stats['disk_percent']}\n")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n👋 Monitoring arrêté")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monitorer le serveur")
    parser.add_argument("--interval", type=int, default=60, help="0 = une seule mesure")
    parser.add_argument("--log", help="Fichier CSV dans logs/")
    args = parser.parse_args()
    if args.interval == 0:
        print_stats(get_stats())
    else:
        monitor_loop(interval=args.interval, log_file=args.log)
