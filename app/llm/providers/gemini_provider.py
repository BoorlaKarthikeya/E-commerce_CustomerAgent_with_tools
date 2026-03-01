"""Google Gemini LLM provider using LangChain ChatGoogleGenerativeAI."""

import os
import time

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.llm.base import BaseLLMProvider, LLMResponse, Message
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


class GeminiProvider(BaseLLMProvider):
    """LLM provider backed by LangChain ChatGoogleGenerativeAI (Google Gemini)."""

    def __init__(
        self,
        model_name: str,
        temperature: float = 0,
        api_key: str | None = None,
        **kwargs,
    ) -> None:
        self._model_name = model_name
        key = api_key or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        self._chat = ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature,
            google_api_key=key,
            **kwargs,
        )

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def provider_name(self) -> str:
        return "gemini"

    def get_chat_model(self):
        """Return the underlying LangChain ChatGoogleGenerativeAI instance."""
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
            provider="gemini",
            model=self.model_name,
            latency_ms=latency_ms,
        )
        return LLMResponse(
            content=content,
            model=self._model_name,
            provider=self.provider_name,
            latency_ms=round(latency_ms, 2),
        )
