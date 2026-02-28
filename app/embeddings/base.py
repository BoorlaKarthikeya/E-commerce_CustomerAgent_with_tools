"""Abstract base for embedding providers."""

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Abstract interface for embedding models. Swap via YAML without code changes."""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Return embedding vector for the given text."""
        ...
