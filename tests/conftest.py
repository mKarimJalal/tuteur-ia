"""
Configuration des tests : mode factice (aucun modèle requis), NIP de test.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("TUTOR_MOCK", "1")
os.environ.setdefault("AGENT_MODE", "local")

import config  # noqa: E402
from security import hash_pin  # noqa: E402

TEST_PIN = "4821"
# config est déjà chargé : on fixe l'empreinte directement
config.CHILD_PIN_HASH = hash_pin(TEST_PIN, iterations=1000)
