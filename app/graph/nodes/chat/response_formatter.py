"""Response formatter node: use LLM to convert structured JSON response to human-readable markdown."""

import json
import re

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt

logger = get_logger(__name__)


def _fallback_format(response) -> str:
    """Fallback when LLM fails or response is not a dict."""
    if not isinstance(response, dict):
        return str(response) if response else ""
    summary = (response.get("summary") or response.get("message") or "").strip()
    details = (response.get("details") or "").strip()
    next_steps = (response.get("next_steps") or "").strip()
    parts = []
    if summary:
        parts.append(f"### {summary}\n")
    if details:
        parts.append(details)
    if next_steps:
        parts.append(f"\n\n> **Next steps:** {next_steps}")
    return "\n\n".join(p.strip() for p in parts if p.strip()) if parts else str(response)


def response_formatter_node(state: ChatState, llm_client) -> dict:
    """Use LLM to format state['response'] into markdown; store in state['formatted_response']."""
    trace_id = state["trace_id"]
    response = state.get("response")

    if not response:
        return {"formatted_response": ""}

    if not isinstance(response, dict):
        return {"formatted_response": str(response)}

    response_json = json.dumps(response, indent=2)
    system = load_prompt("response_formatter")
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Convert this structured response to Markdown:\n\n{response_json}"},
    ]
    try:
        llm_response = llm_client.generate(messages, trace_id)
        raw = (llm_response.get("content") or "").strip()
        if raw:
            raw = re.sub(r"^```(?:markdown|md)?\s*\n?", "", raw)
            raw = re.sub(r"\n?```\s*$", "", raw)
            raw = raw.strip()
        formatted = raw if raw else _fallback_format(response)
    except Exception as e:
        log_structured(
            logger,
            "response_formatter_llm_error",
            trace_id=trace_id,
            extra={"node": "response_formatter", "error": str(e)},
        )
        formatted = _fallback_format(response)

    log_structured(
        logger,
        "response_formatted",
        trace_id=trace_id,
        extra={"node": "response_formatter"},
    )
    return {"formatted_response": formatted}
