"""LangGraph builder: escalation workflow and chat agent StateGraph."""

from langgraph.graph import END, START, StateGraph

from app.fraud.service import FraudService
from app.graph.state import ChatState, EscalationState
from app.graph.nodes import decision_node, execution_node, fraud_node, triage_node
from app.graph.nodes.chat import (
    chat_decision_node,
    chat_execution_node,
    chat_fraud_node,
    identity_node,
    intent_router_node,
    order_action_node,
    policy_validation_node,
    policy_query_node,
    reasoning_node,
    response_formatter_node,
    summarize_orders_node,
    unknown_intent_check_node,
)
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


def _route_by_intent(state: ChatState) -> str:
    """Return next node name from state['intent']. recommendation and price_compare → reasoning; unknown → unknown_intent_check."""
    intent = state.get("intent") or "unknown"
    if intent in ("recommendation", "price_compare"):
        return "reasoning"
    return intent


def _route_after_unknown_check(state: ChatState) -> str:
    """Return next node name after unknown_intent_check: reasoning if tools can handle, else response_formatter."""
    if state.get("tools_can_handle"):
        return "reasoning"
    return "response_formatter"


def get_chat_graph(config_path: str):
    """Build and compile the chat agent StateGraph. Returns compiled graph."""
    llm_client = LLMClient(config_path)
    fraud_service = FraudService()

    def intent_bound(s: ChatState) -> dict:
        return intent_router_node(s, llm_client)

    def fraud_bound(s: ChatState) -> dict:
        return chat_fraud_node(s, fraud_service)

    builder = StateGraph(ChatState)
    builder.add_node("intent_router", intent_bound)
    builder.add_node("identity", identity_node)
    builder.add_node("summarize_orders", summarize_orders_node)
    builder.add_node("order_action", order_action_node)
    builder.add_node("unknown_intent_check", lambda s: unknown_intent_check_node(s, llm_client))
    builder.add_node("policy_query", lambda s: policy_query_node(s, llm_client))
    def reasoning_bound(s: ChatState, config=None) -> dict:
        return reasoning_node(s, config_path, config)
    builder.add_node("reasoning", reasoning_bound)
    builder.add_node("fraud", fraud_bound)
    builder.add_node("policy_validation", lambda s: policy_validation_node(s, llm_client))
    builder.add_node("decision", chat_decision_node)
    builder.add_node("execution", lambda s: chat_execution_node(s, llm_client))
    builder.add_node("response_formatter", lambda s: response_formatter_node(s, llm_client))

    builder.add_edge(START, "intent_router")
    builder.add_conditional_edges(
        "intent_router",
        _route_by_intent,
        {
            "identity": "identity",
            "show_orders": "summarize_orders",
            "order_action": "order_action",
            "policy_query": "policy_query",
            "reasoning": "reasoning",
            "unknown": "unknown_intent_check",
        },
    )
    builder.add_conditional_edges(
        "unknown_intent_check",
        _route_after_unknown_check,
        {"reasoning": "reasoning", "response_formatter": "response_formatter"},
    )
    builder.add_edge("identity", "summarize_orders")
    builder.add_edge("summarize_orders", "response_formatter")
    builder.add_edge("policy_query", "response_formatter")
    builder.add_edge("reasoning", "response_formatter")
    builder.add_edge("order_action", "fraud")
    builder.add_edge("fraud", "policy_validation")
    builder.add_edge("policy_validation", "decision")
    builder.add_edge("decision", "execution")
    builder.add_edge("execution", "response_formatter")
    builder.add_edge("response_formatter", END)

    return builder.compile()
