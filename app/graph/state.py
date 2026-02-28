"""Escalation workflow state for LangGraph."""

from typing import TypedDict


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
