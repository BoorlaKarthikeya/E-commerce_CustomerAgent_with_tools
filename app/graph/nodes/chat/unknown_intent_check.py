"""Unknown intent check: use LLM to decide if available tools can handle the request."""

import json
import logging
from pathlib import Path

from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt

logger = get_logger(__name__)

_TOOLS_CONFIG = Path(__file__).resolve().parent.parent.parent.parent / "config" / "tools_config.json"


def _get_tools_list() -> str:
    """Build a short list of tool names and descriptions from tools_config.json."""
    if not _TOOLS_CONFIG.exists():
        return ""
    with open(_TOOLS_CONFIG, "r") as f:
        config = json.load(f)
    lines = []
    for pt in config.get("python_tools", []):
        if pt.get("enabled", True):
            name = pt.get("name", "")
            desc = pt.get("description", "")
            if name:
                lines.append(f"- {name}: {desc}")
    for mcp in config.get("mcp_servers", []):
        if mcp.get("enabled", True):
            name = mcp.get("name", "")
            if name:
                lines.append(f"- {name} (MCP server)")
    return "\n".join(lines) if lines else ""


_GREETING_RESPONSE = {
    "type": "greeting",
    "tone": "friendly",
    "summary": "Hi! I'm your order assistant.",
    "details": "I can help you view orders, cancel or refund orders, check policies, get recommendations, and compare prices. If you attach any tools or files, I can use those to assist you too.",
    "reasoning": "",
    "next_steps": "Share your email to see orders, ask to cancel an order (e.g. Cancel order 101), or tell me what you need.",
    "data": {},
}


def unknown_intent_check_node(state: ChatState, llm_client: LLMClient) -> dict:
    """
    When intent is unknown, ask LLM if available tools can handle the request.
    If yes: tools_can_handle=True → route to reasoning.
    If no: tools_can_handle=False, response=greeting → route to response_formatter.
    """
    trace_id = state.get("trace_id", "")
    user_message = (state.get("user_message") or "").strip()
    tools_list = _get_tools_list()

    if not tools_list:
        log_structured(logger, "unknown_intent_check no tools", trace_id=trace_id, extra={"node": "unknown_intent_check"})
        return {"tools_can_handle": False, "response": _GREETING_RESPONSE}

    if not user_message:
        return {"tools_can_handle": False, "response": _GREETING_RESPONSE}

    prompt = load_prompt(
        "tool_capability_check",
        tools_list=tools_list,
        user_message=user_message,
    )
    messages = [{"role": "system", "content": prompt}]
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "").strip().lower()

    tools_can_handle = "yes" in raw
    log_structured(
        logger,
        "unknown_intent_check",
        trace_id=trace_id,
        extra={"node": "unknown_intent_check", "tools_can_handle": tools_can_handle, "raw": raw[:50]},
    )
    if tools_can_handle:
        return {"tools_can_handle": True}
    return {"tools_can_handle": False, "response": _GREETING_RESPONSE}
