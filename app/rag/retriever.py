"""Policy retriever: embed policies at init, return best match by cosine similarity."""

import math
from typing import Any

from app.embeddings.client import EmbeddingClient
from app.rag.policy_store import POLICIES
from app.observability.logger import get_logger

logger = get_logger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class PolicyRetriever:
    """Embeds all policy texts at init; retrieve_policy(query) returns best-matching policy dict."""

    def __init__(self, embedding_config_path: str | None = None) -> None:
        self._client = EmbeddingClient(config_path=embedding_config_path)
        self._policies = list(POLICIES)
        self._vectors: list[list[float]] = []
        for p in self._policies:
            vec = self._client.embed(p.get("embed_text", p.get("description", "")))
            self._vectors.append(vec)
        logger.info("PolicyRetriever initialized with %d policies", len(self._policies))

    def retrieve_policy_by_product_id(self, product_id: int) -> dict[str, Any]:
        """Return policy for the given product_id, or empty dict if not found. Use for order_action path."""
        for p in self._policies:
            if p.get("product_id") == product_id:
                policy = dict(p)
                logger.debug(
                    "rag_request product_id_lookup policy_id=%s product_id=%s product_name=%s",
                    policy.get("id"),
                    product_id,
                    policy.get("product_name"),
                )
                return policy
        logger.debug("rag_request product_id_lookup no policy for product_id=%s", product_id)
        return {}

    def retrieve_policy(self, query: str, product_id: int | None = None) -> dict[str, Any]:
        """Return the best-matching policy. If product_id is provided and matches a policy, use it (exact match).
        Otherwise fall back to semantic search by query."""
        if not self._policies:
            logger.debug("rag_request output policy={} (no policies)")
            return {}
        if product_id is not None:
            by_id = self.retrieve_policy_by_product_id(product_id)
            if by_id:
                return by_id
        logger.debug("rag_request input query=%r (fallback to semantic search)", query)
        qvec = self._client.embed(query)
        best_idx = 0
        best_score = -1.0
        for i, pvec in enumerate(self._vectors):
            score = _cosine_similarity(qvec, pvec)
            if score > best_score:
                best_score = score
                best_idx = i
        policy = dict(self._policies[best_idx])
        logger.debug(
            "rag_request output policy_id=%s product_id=%s product_name=%s score=%.4f",
            policy.get("id"),
            policy.get("product_id"),
            policy.get("product_name"),
            best_score,
        )
        return policy
