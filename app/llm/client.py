"""Provider-agnostic LLM client that delegates to configured provider."""

import os
from typing import List

from app.llm.base import BaseLLMProvider, LLMResponse, Message
from app.llm.providers.gemini_provider import GeminiProvider
from app.llm.providers.grok_provider import GrokProvider
from app.llm.providers.ollama_provider import OllamaProvider
from app.llm.providers.openai_provider import OpenAIProvider
from app.utils.config_loader import load_yaml


class LLMClient:
    """Client that loads YAML config and delegates to the active LLM provider."""

    def __init__(self, config_path: str) -> None:
        config = load_yaml(config_path)
        self._config = config
        active = config.get("active_provider", "ollama")
        llm_config = config.get("llm", {})
        provider_config = llm_config.get(active)
        if not provider_config:
            raise ValueError(
                f"Unknown or missing provider '{active}' in config. "
                f"Available: {list(llm_config.keys())}"
            )
        self._provider = self._create_provider(active, provider_config)

    def _create_provider(self, key: str, raw: dict) -> BaseLLMProvider:
        if key == "ollama":
            return OllamaProvider(
                model_name=raw.get("model_name", "gpt-oss"),
                base_url=raw.get("base_url", "http://localhost:11434"),
                temperature=float(raw.get("temperature", 0)),
            )
        if key == "openai":
            api_key = raw.get("api_key") or os.environ.get("OPENAI_API_KEY")
            return OpenAIProvider(
                model_name=raw.get("model_name", "gpt-4o"),
                temperature=float(raw.get("temperature", 0)),
                api_key=api_key,
                base_url=raw.get("base_url"),
            )
        if key == "gemini":
            api_key = raw.get("api_key") or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
            return GeminiProvider(
                model_name=raw.get("model_name", "gemini-1.5-flash"),
                temperature=float(raw.get("temperature", 0)),
                api_key=api_key,
            )
        if key == "grok":
            api_key = raw.get("api_key") or os.environ.get("XAI_API_KEY")
            return GrokProvider(
                model_name=raw.get("model_name", "grok-beta"),
                temperature=float(raw.get("temperature", 0)),
                api_key=api_key,
            )
        raise ValueError(f"Unsupported provider: {key}")

    def generate(
        self,
        messages: List[Message],
        trace_id: str,
    ) -> LLMResponse:
        return self._provider.generate(messages, trace_id)

    def generate_with_tools(
        self,
        messages: List[Message],
        tools: list,
        trace_id: str,
    ) -> LLMResponse:
        """Generate with tools bound; returns content and tool_calls if present."""
        return self._provider.generate_with_tools(messages, tools, trace_id)
