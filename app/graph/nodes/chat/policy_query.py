"""Policy query node: retrieve policy, call LLM with full policy object, set response."""

import json
import re

from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt
from app.rag.retriever import PolicyRetriever

logger = get_logger(__name__)

_retriever: PolicyRetriever | None = None


def _get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever


def _parse_policy_query_response(raw: str) -> str:
    """Parse strict JSON from LLM; return formatted summary+details or raw on failure."""
    s = raw.strip()
    # Extract JSON object (handle markdown code blocks or stray text)
    for pattern in (r"```(?:json)?\s*(\{.*?\})\s*```", r"(\{.*\})"):
        m = re.search(pattern, s, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(1))
                summary = (obj.get("summary") or "").strip()
                details = (obj.get("details") or "").strip()
                if summary and details:
                    return f"{summary}\n\n{details}"
                return summary or details or raw
            except json.JSONDecodeError:
                pass
    try:
        obj = json.loads(s)
        summary = (obj.get("summary") or "").strip()
        details = (obj.get("details") or "").strip()
        if summary and details:
            return f"{summary}\n\n{details}"
        return summary or details or raw
    except json.JSONDecodeError:
        return raw


def _format_policy_for_llm(policy: dict) -> str:
    """Format complete policy object for LLM (exclude embed_text)."""
    return json.dumps({k: v for k, v in policy.items() if k != "embed_text"}, indent=2)


def policy_query_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Retrieve relevant policy, pass full policy object to LLM, return state with response."""
    trace_id = state["trace_id"]
    user_message = (state.get("user_message") or "").strip()
    retriever = _get_retriever()
    policy = retriever.retrieve_policy(user_message)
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
    response_text = _parse_policy_query_response(raw)
    log_structured(
        logger,
        "policy_query_answered",
        trace_id=trace_id,
        extra={"node": "policy_query"},
    )
    return {"response": response_text}
