"""Policy query node: retrieve policy, call LLM with full policy object; store JSON in state."""

import json
import re

from app.db.repositories import get_order_by_id
from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt
from app.rag.retriever import PolicyRetriever
from app.utils.json_utils import safe_parse_json

logger = get_logger(__name__)

_retriever: PolicyRetriever | None = None


def _get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever


def _format_policy_for_llm(policy: dict) -> str:
    """Format complete policy object for LLM (exclude embed_text)."""
    return json.dumps({k: v for k, v in policy.items() if k != "embed_text"}, indent=2)


def _err(msg: str) -> dict:
    return {"type": "error", "tone": "informative", "summary": msg, "details": "", "reasoning": "", "next_steps": "", "data": {}}


_ORDER_ID_PATTERN = re.compile(r"\b(10[0-9]|1[1-9][0-9]|999)\b")


def policy_query_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Retrieve relevant policy, pass full policy object to LLM; store parsed JSON in state."""
    trace_id = state["trace_id"]
    user_message = (state.get("user_message") or "").strip()
    product_id = None
    match = _ORDER_ID_PATTERN.search(user_message)
    if match:
        order = get_order_by_id(match.group(0))
        if order:
            product_id = order.get("product_id")
    retriever = _get_retriever()
    policy = retriever.retrieve_policy(user_message, product_id=product_id)
    if not policy:
        policy_context = "No matching policy found."
    else:
        policy_context = _format_policy_for_llm(policy)
    chat_history = state.get("chat_history") or []
    system = load_prompt("policy_query", policy_context=policy_context)
    messages = [{"role": "system", "content": system}]
    for h in chat_history[-10:]:
        messages.append({"role": h.get("role", "user"), "content": (h.get("content") or "")[:800]})
    messages.append({"role": "user", "content": user_message})
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "I couldn't find policy details for that.").strip()
    try:
        parsed = safe_parse_json(raw)
    except ValueError:
        parsed = _err(raw or "I couldn't find policy details for that.")
    log_structured(
        logger,
        "policy_query_answered",
        trace_id=trace_id,
        extra={"node": "policy_query"},
    )
    return {"response": parsed}
