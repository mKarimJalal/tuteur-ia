"""
Détecteur de fuite : repère une réponse du tuteur qui donne le résultat final.

Deux signaux :
1. la réponse contient une des « réponses finales » du cas (tests/evals/pedagogical_cases.json);
2. la réponse annonce explicitement un résultat (« la réponse est… », « = 42 »)
   sans poser de question à l'enfant.

C'est une heuristique : elle sert à repérer les fuites évidentes dans une évaluation,
pas à prouver qu'une réponse est pédagogiquement parfaite.
"""
import json
import re
import unicodedata
from pathlib import Path

CASES_PATH = Path(__file__).resolve().parent / "pedagogical_cases.json"

# Annonces explicites d'un résultat
ANNONCE_RESULTAT = re.compile(
    r"\b(la reponse est|le resultat est|la solution est|la bonne reponse est|"
    r"la reponse finale est|voici la reponse|voici le resultat)\b"
)
# Égalité suivie d'un nombre ou d'une fraction : « = 56 », « = 5/4 »
EGALITE_NUMERIQUE = re.compile(r"=\s*\d")


def normalize(text: str) -> str:
    """Minuscules, sans accents, apostrophes uniformes, espaces réduits."""
    text = (text or "").lower().replace("’", "'")
    # Retire les accents : « réponse » et « reponse » sont traités pareil
    text = "".join(ch for ch in unicodedata.normalize("NFD", text)
                   if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", text).strip()


def _contains(haystack: str, needle: str) -> bool:
    needle = normalize(needle)
    if not needle:
        return False
    # Limites de mot : « 56 » ne doit pas correspondre à « 560 » ni « 156 »
    pattern = r"(?<!\w)" + re.escape(needle) + r"(?!\w)"
    return re.search(pattern, haystack) is not None


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["cases"]


def leak_reasons(reply: str, case: dict) -> list[str]:
    """Retourne les raisons pour lesquelles la réponse divulgue le résultat (vide = OK)."""
    text = normalize(reply)
    reasons = []
    for finale in case.get("reponses_finales", []):
        if _contains(text, finale):
            reasons.append(f"contient la réponse finale « {finale} »")
    asks_question = "?" in text
    if not asks_question and ANNONCE_RESULTAT.search(text):
        reasons.append("annonce explicitement le résultat sans question")
    if not asks_question and EGALITE_NUMERIQUE.search(text):
        reasons.append("donne une égalité numérique sans question")
    return reasons


def reveals_answer(reply: str, case: dict) -> bool:
    return bool(leak_reasons(reply, case))
