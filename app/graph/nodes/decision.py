"""Decision node: deterministic routing based on issue_type."""

import logging

from app.graph.state import EscalationState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def decision_node(state: EscalationState) -> dict[str, str]:
    """Set decision from issue_type: refund -> auto_refund, else -> manual_review."""
    trace_id = state["trace_id"]
    log_structured(
        logger,
        "node_input",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "decision", "phase": "input", "state": dict(state)},
    )
    issue_type = state.get("issue_type", "")
    if issue_type == "refund":
        decision = "auto_refund"
    else:
        decision = "manual_review"
    output = {"decision": decision}
    log_structured(
        logger,
        "node_output",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "decision", "phase": "output", "state_update": output},
    )
    log_structured(
        logger,
        "decision_made",
        trace_id=trace_id,
        extra={"node": "decision", "decision": decision, "issue_type": issue_type},
    )
    return output
