"""LangGraph builder: escalation workflow StateGraph."""

from langgraph.graph import END, START, StateGraph

from app.graph.state import EscalationState
from app.graph.nodes import decision_node, execution_node, triage_node
from app.llm.client import LLMClient


def get_graph(config_path: str):
    """Build and compile the escalation StateGraph. Returns compiled graph."""
    llm_client = LLMClient(config_path)

    def triage_bound(state: EscalationState) -> dict[str, str]:
        return triage_node(state, llm_client)

    builder = StateGraph(EscalationState)
    builder.add_node("triage", triage_bound)
    builder.add_node("decision", decision_node)
    builder.add_node("execution", execution_node)

    builder.add_edge(START, "triage")
    builder.add_edge("triage", "decision")
    builder.add_edge("decision", "execution")
    builder.add_edge("execution", END)

    return builder.compile()
