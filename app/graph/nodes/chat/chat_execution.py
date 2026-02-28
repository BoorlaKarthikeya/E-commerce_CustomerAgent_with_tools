"""Execution node for chat: call LLM with execution_formatter prompt to generate final response."""

import json
import logging
import re

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt

logger = get_logger(__name__)


def _build_state_context(state: ChatState) -> str:
    """Build JSON string of relevant state for execution_formatter."""
    ctx = {
        "intent": state.get("intent", ""),
        "selected_order_id": state.get("selected_order_id", ""),
        "fraud_probability": state.get("fraud_probability", 0.0),
        "fraud_risk_level": state.get("fraud_risk_level", ""),
        "policy_allowed": state.get("policy_allowed", False),
        "policy_reason": state.get("policy_reason", ""),
        "decision": state.get("decision", ""),
    }
    return json.dumps(ctx, indent=2)


def _parse_execution_response(raw: str) -> str:
    """Parse strict JSON from LLM; return formatted summary+details or raw on failure."""
    s = raw.strip()
    for pattern in (r"```(?:json)?\s*(\{.*?\})\s*```", r"(\{.*\})"):
        m = re.search(pattern, s, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(1))
                summary = (obj.get("summary") or obj.get("message") or "").strip()
                details = (obj.get("details") or "").strip()
                if summary and details:
                    return f"{summary}\n\n{details}"
                return summary or details or raw
            except json.JSONDecodeError:
                pass
    try:
        obj = json.loads(s)
        summary = (obj.get("summary") or obj.get("message") or "").strip()
        details = (obj.get("details") or "").strip()
        if summary and details:
            return f"{summary}\n\n{details}"
        return summary or details or raw
    except json.JSONDecodeError:
        return raw


def chat_execution_node(state: ChatState, llm_client) -> dict:
    """Call LLM with execution_formatter prompt; parse JSON; set response and execution_status."""
    trace_id = state["trace_id"]
    decision = state.get("decision", "")

    state_context = _build_state_context(state)
    system = load_prompt("execution_formatter", state_context=state_context)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "Generate the final response for the user based on the state above."},
    ]
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "").strip()
    response_text = _parse_execution_response(raw)

    log_structured(
        logger,
        "execution_completed",
        trace_id=trace_id,
        extra={"node": "execution", "decision": decision},
    )
    return {"response": response_text, "execution_status": decision}
