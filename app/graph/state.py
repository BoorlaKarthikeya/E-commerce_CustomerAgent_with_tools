"""Escalation workflow state for LangGraph."""

from typing import TypedDict


class EscalationState(TypedDict):
    """State carried through the escalation workflow."""

    trace_id: str
    ticket_id: str
    customer_message: str
    issue_type: str
    decision: str
    execution_status: str
