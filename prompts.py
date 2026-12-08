"""
Chargement des prompts (gabarits Jinja2 dans prompts/).
"""
from datetime import datetime

from jinja2 import Template

from config import CHILD_AGE, CHILD_GRADE, PROMPTS_DIR


def render(name: str, **kwargs) -> str:
    template = Template((PROMPTS_DIR / name).read_text(encoding="utf-8"))
    return template.render(**kwargs).strip()


def tutor_system_prompt(context: str = "") -> str:
    """Prompt système du tuteur socratique, avec le contexte RAG s'il y en a."""
    prompt = render(
        "tutor_system.md",
        child_age=CHILD_AGE,
        child_grade=CHILD_GRADE,
        current_date=datetime.now().strftime("%Y-%m-%d"),
    )
    if context:
        prompt += "\n\n" + render("rag_context.md", context=context)
    return prompt
