"""
Registre des skills (fonctions appelables par l'agent).
Les écritures dans Obsidian sont limitées au dossier du tuteur (OBSIDIAN_WRITE_FOLDER).
"""
from config import OBSIDIAN_WRITE_FOLDER

# Définition des skills (format OpenAI function calling)
SKILLS = [
    {
        "type": "function",
        "function": {
            "name": "search_vault",
            "description": "Recherche dans les notes de cours (RAG sur le coffre Obsidian)",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Requête en langage naturel"},
                    "top_k": {"type": "integer", "default": 3, "description": "Nombre de résultats"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": f"Crée une note dans le dossier {OBSIDIAN_WRITE_FOLDER}/ d'Obsidian",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": f"Chemin (ex: {OBSIDIAN_WRITE_FOLDER}/fractions.md)"},
                    "content": {"type": "string", "description": "Contenu Markdown"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "append_note",
            "description": f"Ajoute du contenu à une note du dossier {OBSIDIAN_WRITE_FOLDER}/",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
            },
        },
    },
]


def execute_skill(name: str, arguments: dict):
    """Exécute un skill par son nom."""
    if name == "search_vault":
        from retrieve import retrieve_from_vault
        return retrieve_from_vault(arguments["query"], arguments.get("top_k", 3))

    from obsidian_client import ObsidianClient
    obsidian = ObsidianClient()
    if name == "create_note":
        return obsidian.write_note(arguments["path"], arguments["content"])
    if name == "append_note":
        return obsidian.append_to_note(arguments["path"], arguments["content"])
    raise ValueError(f"Skill inconnu : {name}")


def get_tools_description() -> str:
    """Retourne une description texte des tools pour le prompt."""
    return "\n".join(f"- {s['function']['name']} : {s['function']['description']}"
                     for s in SKILLS)
