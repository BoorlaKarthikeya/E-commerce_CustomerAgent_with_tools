"""Execution node: apply decision and set execution_status."""

import logging

from app.graph.state import EscalationState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def execution_node(state: EscalationState) -> dict[str, str]:
    """Set execution_status from decision: auto_refund -> refund_processed, else -> escalated_to_human."""
    trace_id = state["trace_id"]
    log_structured(
        logger,
        "node_input",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "execution", "phase": "input", "state": dict(state)},
    )
    decision = state.get("decision", "")
    if decision == "auto_refund":
        execution_status = "refund_processed"
    else:
        execution_status = "escalated_to_human"
    output = {"execution_status": execution_status}
    log_structured(
        logger,
        "node_output",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "execution", "phase": "output", "state_update": output},
    )
    log_structured(
        logger,
        "execution_completed",
        trace_id=trace_id,
        extra={
            "node": "execution",
            "execution_status": execution_status,
            "decision": decision,
        },
    )
    return output
