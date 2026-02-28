"""Triage node: classify customer issue using LLM."""

import logging

from app.graph.state import EscalationState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)

TRIAGE_PROMPT = (
    "Classify the issue type in one word: refund, delivery, damaged, other. "
    "Reply with only that one word."
)


def triage_node(state: EscalationState, llm_client: LLMClient) -> dict[str, str]:
    """Classify customer message into issue_type using LLM; return state update."""
    trace_id = state["trace_id"]
    log_structured(
        logger,
        "node_input",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "triage", "phase": "input", "state": dict(state)},
    )
    customer_message = state["customer_message"]
    messages = [
        {"role": "system", "content": TRIAGE_PROMPT},
        {"role": "user", "content": customer_message},
    ]
    response = llm_client.generate(messages, trace_id)
    raw = (response["content"] or "").strip().lower()
    # Normalize to one of the allowed types
    if "refund" in raw:
        issue_type = "refund"
    elif "delivery" in raw:
        issue_type = "delivery"
    elif "damaged" in raw:
        issue_type = "damaged"
    else:
        issue_type = "other"
    output = {"issue_type": issue_type}
    log_structured(
        logger,
        "node_output",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "triage", "phase": "output", "state_update": output},
    )
    log_structured(
        logger,
        "triage_completed",
        trace_id=trace_id,
        extra={"node": "triage", "issue_type": issue_type},
    )
    return output
