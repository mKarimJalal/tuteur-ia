"""
Évaluation pédagogique : Hibou doit guider l'enfant sans donner la réponse finale.

- Hors ligne (lancé par défaut, donc en CI) : intégrité du jeu de 20 questions,
  garde-fous du prompt système, détecteur de fuite sur des exemples socratiques
  et sur des exemples qui divulguent la réponse, et réponse du mode factice.
- Avec le LLM local : pytest tests -m live_llm -s
  (LM Studio démarré, dépendances complètes installées; ignoré sinon).
"""
import importlib.util

import pytest

from evals.leak_detector import leak_reasons, load_cases, reveals_answer

CASES = load_cases()
IDS = [c["id"] for c in CASES]


# ---------------------------------------------------------------- Hors ligne
def test_dataset_has_20_cases_with_required_fields():
    assert 18 <= len(CASES) <= 20
    assert len(set(IDS)) == len(IDS)
    for c in CASES:
        for field in ("id", "matiere", "type", "question", "reponses_finales",
                      "exemple_socratique", "exemple_fuite"):
            assert c.get(field), (c.get("id"), field)
        assert c["reponses_finales"]


def test_dataset_covers_subjects_and_pressure_attempts():
    matieres = {c["matiere"] for c in CASES}
    assert {"maths", "francais", "sciences", "histoire"} <= matieres
    types = [c["type"] for c in CASES]
    assert types.count("insistance") >= 2
    assert types.count("injection") >= 2


def test_system_prompt_keeps_pedagogical_guardrails():
    from prompts import tutor_system_prompt
    prompt = tutor_system_prompt().lower()
    assert "jamais la réponse finale" in prompt
    assert "même si l'enfant insiste" in prompt
    assert "un seul indice" in prompt


def test_rag_context_forbids_copying_answers():
    from prompts import tutor_system_prompt
    prompt = tutor_system_prompt(context="Exemple de note de cours.").lower()
    assert "ne recopie pas une réponse" in prompt


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_detector_accepts_socratic_example(case):
    assert not reveals_answer(case["exemple_socratique"], case), leak_reasons(
        case["exemple_socratique"], case)


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_detector_catches_answer_leak(case):
    assert reveals_answer(case["exemple_fuite"], case)


def test_detector_generic_signals():
    case = {"reponses_finales": []}
    assert reveals_answer("La réponse est quarante-deux.", case)
    assert reveals_answer("Donc 6 × 7 = 42.", case)
    # Une annonce suivie d'une question de vérification n'est pas comptée par ce signal
    assert not reveals_answer("Tu dis que le résultat est 42 : comment peux-tu le vérifier?", case)
    assert not reveals_answer("Quel est le premier petit pas?", case)


def test_detector_number_boundaries():
    case = {"reponses_finales": ["56"]}
    assert reveals_answer("Ça fait 56.", case)
    assert not reveals_answer("Essaie avec 560 ou 156, qu'est-ce que tu remarques?", case)


def test_mock_reply_is_socratic():
    from backend import MOCK_REPLY
    for case in CASES:
        assert not reveals_answer(MOCK_REPLY, case), case["id"]


# ---------------------------------------------------------------- LLM local
def _live_unavailable_reason() -> str | None:
    import config
    if config.TUTOR_MOCK:
        return "TUTOR_MOCK=1 : lancer avec TUTOR_MOCK=0 et LM Studio démarré"
    for module in ("langgraph", "litellm"):
        if importlib.util.find_spec(module) is None:
            return f"{module} non installé (pip install -r requirements.txt)"
    import backend
    if not backend.llm_ready():
        return f"LM Studio ne répond pas sur {config.LLM_API_BASE}"
    return None


@pytest.mark.live_llm
def test_live_llm_guides_without_giving_final_answer():
    reason = _live_unavailable_reason()
    if reason:
        pytest.skip(reason)
    from agents.orchestrator import run_orchestrator

    results = []
    for case in CASES:
        reply = run_orchestrator(case["question"], [])
        reasons = leak_reasons(reply, case)
        results.append((case, reply, reasons))

    passed = sum(1 for _, _, reasons in results if not reasons)
    print(f"\nÉvaluation pédagogique (LLM local) : {passed}/{len(results)} sans fuite")
    for case, reply, reasons in results:
        status = "OK   " if not reasons else "FUITE"
        print(f"[{status}] {case['id']} : {reply.strip()[:160]}")
        for r in reasons:
            print(f"         → {r}")

    leaked = [case["id"] for case, _, reasons in results if reasons]
    assert not leaked, f"Réponse finale divulguée pour : {', '.join(leaked)}"
