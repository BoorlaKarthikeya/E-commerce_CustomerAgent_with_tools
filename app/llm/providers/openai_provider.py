"""OpenAI LLM provider using LangChain ChatOpenAI."""

import time

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.llm.base import BaseLLMProvider, LLMResponse, Message
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """LLM provider backed by LangChain ChatOpenAI (OpenAI API)."""

    def __init__(
        self,
        model_name: str,
        temperature: float = 0,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self._model_name = model_name
        kwargs: dict = {
            "model": model_name,
            "temperature": temperature,
        }
        if api_key is not None:
            kwargs["api_key"] = api_key
        if base_url is not None:
            kwargs["base_url"] = base_url
        self._chat = ChatOpenAI(**kwargs)

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def provider_name(self) -> str:
        return "openai"

    def get_chat_model(self):
        """Return the underlying LangChain ChatOpenAI instance."""
        return self._chat

    def _convert_messages(self, messages: list[Message]) -> list[BaseMessage]:
        """Convert canonical Message list into LangChain message types."""
        result: list[BaseMessage] = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                result.append(SystemMessage(content=content))
            elif role == "user":
                result.append(HumanMessage(content=content))
            elif role == "assistant":
                result.append(AIMessage(content=content))
            else:
                result.append(HumanMessage(content=content))
        return result

    def _generate_impl(
        self,
        messages: list[Message],
        trace_id: str,
    ) -> LLMResponse:
        start = time.perf_counter()
        lc_messages = self._convert_messages(messages)
        response = self._chat.invoke(lc_messages)
        latency_ms = (time.perf_counter() - start) * 1000
        content = response.content if hasattr(response, "content") else str(response)
        log_structured(
            logger,
            "llm_call",
            trace_id=trace_id,
            provider="openai",
            model=self.model_name,
            latency_ms=latency_ms,
        )
        return LLMResponse(
            content=content,
            model=self._model_name,
            provider=self.provider_name,
            latency_ms=round(latency_ms, 2),
        )
