"""OpenAI embedding provider (placeholder for future use)."""

from app.embeddings.base import EmbeddingProvider


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """Placeholder for OpenAI embeddings. Not implemented yet."""

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError(
            "OpenAI embedding provider not implemented; use active_provider: ollama in embeddings.yaml"
        )
