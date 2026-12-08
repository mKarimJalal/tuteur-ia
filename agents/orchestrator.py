"""
Orchestrateur avec LangGraph : routeur → RAG → préparation du prompt → LLM.
Le serveur utilise prepare() puis diffuse la réponse du LLM en continu;
run_orchestrator() fait tout le graphe d'un coup (CLI, tests).
"""
from typing import TypedDict

from langgraph.graph import END, StateGraph

from prompts import tutor_system_prompt
from router import get_response, route_query

MAX_HISTORY_MESSAGES = 8


class AgentState(TypedDict, total=False):
    query: str
    history: list
    context: str
    route: str
    messages: list
    response: str


def router_node(state: AgentState) -> AgentState:
    """Décide quel modèle utiliser (local par défaut)."""
    return {"route": route_query(state["query"])}


def rag_node(state: AgentState) -> AgentState:
    """Récupère le contexte RAG; le tuteur fonctionne aussi sans index."""
    try:
        from retrieve import retrieve_from_vault
        chunks = retrieve_from_vault(state["query"], top_k=3)
    except Exception as e:  # ChromaDB ou modèle d'embedding indisponible
        print(f"⚠️ RAG indisponible : {e}")
        chunks = []
    return {"context": "\n\n".join(chunks)}


def prompt_node(state: AgentState) -> AgentState:
    """Assemble le prompt socratique, l'historique récent et la question."""
    history = [
        {"role": m["role"], "content": str(m["content"])[:2000]}
        for m in state.get("history", [])[-MAX_HISTORY_MESSAGES:]
        if m.get("role") in {"user", "assistant"}
    ]
    messages = [
        {"role": "system", "content": tutor_system_prompt(state.get("context", ""))},
        *history,
        {"role": "user", "content": state["query"]},
    ]
    return {"messages": messages}


def llm_node(state: AgentState) -> AgentState:
    """Appelle le LLM choisi (réponse complète, sans streaming)."""
    response = get_response(state["messages"], model=state["route"])
    return {"response": response.choices[0].message.content}


def build_graph(with_llm: bool = True):
    """Construit le graphe LangGraph."""
    workflow = StateGraph(AgentState)
    workflow.add_node("router", router_node)
    workflow.add_node("rag", rag_node)
    workflow.add_node("prompt", prompt_node)
    workflow.set_entry_point("router")
    workflow.add_edge("router", "rag")
    workflow.add_edge("rag", "prompt")
    if with_llm:
        workflow.add_node("llm", llm_node)
        workflow.add_edge("prompt", "llm")
        workflow.add_edge("llm", END)
    else:
        workflow.add_edge("prompt", END)
    return workflow.compile()


_prepare_graph = None
_full_graph = None


def prepare(query: str, history: list | None = None) -> tuple[list, str]:
    """Retourne (messages, modèle) prêts pour un appel LLM en streaming."""
    global _prepare_graph
    if _prepare_graph is None:
        _prepare_graph = build_graph(with_llm=False)
    state = _prepare_graph.invoke({"query": query, "history": history or []})
    return state["messages"], state["route"]


def run_orchestrator(query: str, history: list | None = None) -> str:
    """Point d'entrée complet (sans streaming)."""
    global _full_graph
    if _full_graph is None:
        _full_graph = build_graph(with_llm=True)
    return _full_graph.invoke({"query": query, "history": history or []})["response"]


if __name__ == "__main__":
    print(run_orchestrator("Je comprends pas comment faire 3/4 + 1/2"))
