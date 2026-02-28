"""Policy validation node: retrieve policy by product, ask LLM with full policy object, set policy_allowed."""

import json
import re

from app.db.repositories import get_order_by_id
from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.rag.retriever import PolicyRetriever

logger = get_logger(__name__)

_retriever: PolicyRetriever | None = None


def _get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever


def _format_policy_for_llm(policy: dict) -> str:
    """Format complete policy object for LLM context (no truncation)."""
    return json.dumps({k: v for k, v in policy.items() if k != "embed_text"}, indent=2)


POLICY_VERIFICATION_PROMPT = """You are a policy checker. Given the refund/cancellation policy (full object below) and the customer request, decide whether the request is ALLOWED or DISALLOWED under the policy.

You must reply in this exact format:
First line: either "ALLOW" or "DISALLOW" (nothing else on that line).
Second line: A clear, brief reason explaining why the request is accepted or rejected under the policy. The customer will see this reason, so write it in plain language."""


def policy_validation_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Resolve order's product; retrieve policy by product; pass full policy object to LLM; set policy_allowed."""
    trace_id = state["trace_id"]
    selected_order_id = state.get("selected_order_id") or ""
    user_message = (state.get("user_message") or "").strip()
    order = get_order_by_id(selected_order_id) if selected_order_id else None
    product_name = (order.get("product_name", "") or "").strip() if order else ""
    query = f"product {product_name} refund policy" if product_name else f"order {selected_order_id} refund policy"
    retriever = _get_retriever()
    policy = retriever.retrieve_policy(query)
    policy_text = (policy.get("description", "") or "") if policy else ""

    if not policy:
        policy_allowed = False
        policy_reason = "No applicable policy found for this product."
        log_structured(
            logger,
            "policy_checked",
            trace_id=trace_id,
            extra={
                "node": "policy_validation",
                "selected_order_id": selected_order_id,
                "policy_allowed": policy_allowed,
                "reason": "no_policy",
            },
        )
        return {"policy_text": "", "policy_allowed": policy_allowed, "policy_reason": policy_reason}

    policy_context = _format_policy_for_llm(policy)
    system = f"{POLICY_VERIFICATION_PROMPT}\n\nPolicy (complete object):\n{policy_context}"
    user_content = f"Customer request: {user_message or 'Refund/cancel'}. Order: {selected_order_id or 'unknown'}. Product: {product_name or 'unknown'}."
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_content},
    ]
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "").strip()
    raw_upper = raw.upper()
    lines = [ln.strip() for ln in raw.split("\n") if ln.strip()]
    first_line = (lines[0] if lines else "").upper()
    # Reason: second line, or rest of first line after ALLOW/DISALLOW
    policy_reason = ""
    if len(lines) >= 2:
        policy_reason = lines[1].strip()
    elif lines:
        for token in ("ALLOW", "DISALLOW"):
            idx = first_line.find(token)
            if idx != -1:
                after = (lines[0][idx + len(token) :].strip(" :.-,") or "").strip()
                if after:
                    policy_reason = after
                break

    allow_match = re.search(r"\bALLOW\b", raw_upper)
    disallow_match = re.search(r"\bDISALLOW\b", raw_upper)
    if allow_match and (not disallow_match or allow_match.start() < disallow_match.start()):
        policy_allowed = True
    elif disallow_match:
        policy_allowed = False
    else:
        policy_allowed = False
        policy_reason = policy_reason or "Unable to determine policy eligibility."
        logger.warning("policy_validation could not parse ALLOW/DISALLOW from LLM: %r", raw[:200])

    if not policy_reason:
        policy_reason = "Policy check completed." if policy_allowed else "Request does not meet the policy criteria."

    log_structured(
        logger,
        "policy_checked",
        trace_id=trace_id,
        extra={
            "node": "policy_validation",
            "selected_order_id": selected_order_id,
            "policy_allowed": policy_allowed,
            "policy_reason": policy_reason[:100],
        },
    )
    return {"policy_text": policy_text, "policy_allowed": policy_allowed, "policy_reason": policy_reason}
