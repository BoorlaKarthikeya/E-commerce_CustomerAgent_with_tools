"""LangGraph builder: escalation workflow StateGraph."""

from langgraph.graph import END, START, StateGraph

from app.fraud.service import FraudService
from app.graph.state import EscalationState
from app.graph.nodes import decision_node, execution_node, fraud_node, triage_node
from app.llm.client import LLMClient


def get_graph(config_path: str):
    """Build and compile the escalation StateGraph. Returns compiled graph."""
    llm_client = LLMClient(config_path)
    fraud_service = FraudService()

    def triage_bound(state: EscalationState) -> dict:
        return triage_node(state, llm_client)

    def fraud_bound(state: EscalationState) -> dict:
        return fraud_node(state, fraud_service)

    builder = StateGraph(EscalationState)
    builder.add_node("triage", triage_bound)
    builder.add_node("fraud", fraud_bound)
    builder.add_node("decision", decision_node)
    builder.add_node("execution", execution_node)

    builder.add_edge(START, "triage")
    builder.add_edge("triage", "fraud")
    builder.add_edge("fraud", "decision")
    builder.add_edge("decision", "execution")
    builder.add_edge("execution", END)

    return builder.compile()
