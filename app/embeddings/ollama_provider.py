"""Ollama embedding provider using /api/embed."""

import json
import urllib.request

from app.embeddings.base import EmbeddingProvider
from app.observability.logger import get_logger

logger = get_logger(__name__)


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Embedding provider using Ollama /api/embed."""

    def __init__(
        self,
        model: str = "nomic-embed-text",
        base_url: str = "http://localhost:11434",
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")

    def embed(self, text: str) -> list[float]:
        url = f"{self.base_url}/api/embed"
        payload = {"model": self.model, "input": text}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
        embeddings = data.get("embeddings", [])
        if not embeddings:
            logger.warning("Ollama returned no embeddings for input")
            return []
        return list(embeddings[0])
