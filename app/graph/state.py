"""Escalation workflow state for LangGraph."""

from typing import Any, TypedDict


class EscalationState(TypedDict, total=False):
    """State carried through the escalation workflow."""

    trace_id: str
    ticket_id: str
    customer_message: str
    issue_type: str
    fraud_probability: float
    fraud_risk_level: str
    decision: str
    execution_status: str


class ChatState(TypedDict, total=False):
    """State for multi-turn chat agent; persists between turns."""

    trace_id: str
    user_message: str
    chat_history: list  # list of {"role": "user"|"assistant", "content": str} for full context at each LLM call
    email: str
    user_id: str
    orders: list
    selected_order_id: str
    intent: str
    fraud_probability: float
    fraud_risk_level: str
    decision: str
    execution_status: str
    response: dict | None
    formatted_response: str
    policy_text: str
    policy_allowed: bool
    policy_reason: str
    order_status: str
    request_type: str  # "cancel" | "refund"
    last_tool_calls: list  # tool names from last round, for debug panel
    tools_can_handle: bool  # set by unknown_intent_check when intent is unknown
