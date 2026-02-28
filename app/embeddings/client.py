"""Embedding client: loads active provider from YAML and delegates embed()."""

from pathlib import Path

from app.embeddings.base import EmbeddingProvider
from app.embeddings.ollama_provider import OllamaEmbeddingProvider
from app.embeddings.openai_provider import OpenAIEmbeddingProvider
from app.observability.logger import get_logger
from app.utils.config_loader import load_yaml

logger = get_logger(__name__)


def _provider_factory(key: str, config: dict) -> EmbeddingProvider:
    if key == "ollama":
        return OllamaEmbeddingProvider(
            model=config.get("model", "nomic-embed-text"),
            base_url=config.get("base_url", "http://localhost:11434"),
        )
    if key == "openai":
        return OpenAIEmbeddingProvider()
    raise ValueError(f"Unknown embedding provider: {key!r}. Available: ollama, openai")


class EmbeddingClient:
    """Loads active embedding provider from YAML; switching requires only config change."""

    def __init__(self, config_path: str | None = None) -> None:
        if config_path is None:
            config_path = str(Path(__file__).resolve().parent / "embeddings.yaml")
        raw = load_yaml(config_path)
        active = raw.get("active_provider", "ollama")
        provider_config = raw.get("providers", {}).get(active, {})
        self._provider = _provider_factory(active, provider_config)
        logger.info("EmbeddingClient initialized with provider=%s", active)

    def embed(self, text: str) -> list[float]:
        return self._provider.embed(text)
