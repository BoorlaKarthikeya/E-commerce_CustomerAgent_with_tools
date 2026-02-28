"""Embedding providers and client."""

from app.embeddings.base import EmbeddingProvider
from app.embeddings.client import EmbeddingClient

__all__ = ["EmbeddingProvider", "EmbeddingClient"]
