"""Execution node for chat: call LLM with execution_formatter prompt; store JSON in state."""

import json

from app.db.repositories import update_order_status
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt
from app.utils.json_utils import safe_parse_json

logger = get_logger(__name__)


def _build_state_context(state: ChatState) -> str:
    """Build JSON string of relevant state for execution_formatter."""
    ctx = {
        "intent": state.get("intent", ""),
        "selected_order_id": state.get("selected_order_id", ""),
        "order_status": state.get("order_status", ""),
        "request_type": state.get("request_type", ""),
        "user_message": state.get("user_message", ""),
        "fraud_probability": state.get("fraud_probability", 0.0),
        "fraud_risk_level": state.get("fraud_risk_level", ""),
        "policy_allowed": state.get("policy_allowed", False),
        "policy_reason": state.get("policy_reason", ""),
        "decision": state.get("decision", ""),
    }
    return json.dumps(ctx, indent=2)


def _err(msg: str) -> dict:
    return {"type": "error", "tone": "informative", "summary": msg, "details": "", "reasoning": "", "next_steps": "", "data": {}}


def chat_execution_node(state: ChatState, llm_client) -> dict:
    """Call LLM with execution_formatter prompt; store parsed JSON in state."""
    trace_id = state["trace_id"]
    decision = state.get("decision", "")

    state_context = _build_state_context(state)
    system = load_prompt("execution_formatter", state_context=state_context)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "Generate the final response for the user based on the state above."},
    ]
    log_structured(
        logger,
        "chat_execution_input",
        trace_id=trace_id,
        extra={"node": "execution", "messages": messages, "state_context": state_context},
    )
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "").strip()
    try:
        parsed = safe_parse_json(raw)
    except ValueError:
        parsed = _err(raw or "Unable to generate response.")

    selected_order_id = state.get("selected_order_id") or ""
    request_type = state.get("request_type", "")
    orders = list(state.get("orders") or [])

    order_status = state.get("order_status", "")
    if decision == "allowed" and selected_order_id:
        if order_status == "in_transit":
            new_status = "refund_successful"
        elif order_status == "delivered":
            new_status = "refund_initiated"
        else:
            new_status = "refund_pending"
        if update_order_status(selected_order_id, new_status):
            orders = [
                {**o, "status": new_status} if str(o.get("order_id")) == str(selected_order_id) else o
                for o in orders
            ]
            log_structured(
                logger,
                "order_status_updated",
                trace_id=trace_id,
                extra={"node": "execution", "order_id": selected_order_id, "new_status": new_status},
            )

    log_structured(
        logger,
        "chat_execution_output",
        trace_id=trace_id,
        extra={"node": "execution", "decision": decision, "response": parsed, "raw_content": raw},
    )
    out = {"response": parsed, "execution_status": decision}
    if decision == "allowed" and selected_order_id:
        out["orders"] = orders
    return out
