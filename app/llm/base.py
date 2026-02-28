"""Abstract base for LLM providers."""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, List, TypedDict

try:
    from typing import NotRequired
except ImportError:
    from typing_extensions import NotRequired

from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


class Message(TypedDict):
    """Canonical message for multi-turn conversations."""

    role: str  # "system", "user", "assistant"
    content: str


class ToolCall(TypedDict):
    """Single tool call from the model."""

    name: str
    arguments: dict


class LLMResponse(TypedDict):
    """Structured response from an LLM call. tool_calls is optional (only for tool-binding calls)."""

    content: str
    model: str
    provider: str
    latency_ms: float
    tool_calls: NotRequired[List[ToolCall]]


class BaseLLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model identifier for this provider."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier (e.g. 'ollama', 'openai')."""
        ...

    @abstractmethod
    def get_chat_model(self) -> Any:
        """Return the underlying LangChain chat model instance."""
        ...

    def generate(
        self,
        messages: List[Message],
        trace_id: str,
    ) -> LLMResponse:
        """Generate a completion; logs input/output at DEBUG level."""
        if logger.isEnabledFor(logging.DEBUG):
            log_structured(
                logger,
                "llm_call_input",
                trace_id=trace_id,
                level=logging.DEBUG,
                extra={"messages": list(messages)},
            )
        response = self._generate_impl(messages, trace_id)
        if logger.isEnabledFor(logging.DEBUG):
            log_structured(
                logger,
                "llm_call_output",
                trace_id=trace_id,
                level=logging.DEBUG,
                extra={"response": dict(response)},
            )
        return response

    def generate_with_tools(
        self,
        messages: List[Message],
        tools: list,
        trace_id: str,
    ) -> LLMResponse:
        """
        Generate with tools bound; converts messages, invokes model, returns content and tool_calls.
        Logs input/output at DEBUG. Does not break existing generate().
        """
        if logger.isEnabledFor(logging.DEBUG):
            log_structured(
                logger,
                "llm_tools_input",
                trace_id=trace_id,
                level=logging.DEBUG,
                extra={"messages": list(messages), "tool_count": len(tools)},
            )
        start = time.perf_counter()
        lc_messages = self._convert_messages(messages)
        chat_model = self.get_chat_model()
        bound = chat_model.bind_tools(tools)
        response = bound.invoke(lc_messages)
        latency_ms = (time.perf_counter() - start) * 1000
        content = response.content if hasattr(response, "content") else str(response)
        tool_calls: List[ToolCall] | None = None
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_calls = [
                ToolCall(name=tc.get("name", ""), arguments=tc.get("args") or {})
                for tc in response.tool_calls
            ]
        out: LLMResponse = {
            "content": content or "",
            "model": self.model_name,
            "provider": self.provider_name,
            "latency_ms": round(latency_ms, 2),
        }
        if tool_calls is not None:
            out["tool_calls"] = tool_calls
        if logger.isEnabledFor(logging.DEBUG):
            log_structured(
                logger,
                "llm_tools_output",
                trace_id=trace_id,
                level=logging.DEBUG,
                extra={"response": dict(out)},
            )
        log_structured(
            logger,
            "llm_call",
            trace_id=trace_id,
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=round(latency_ms, 2),
        )
        return out

    @abstractmethod
    def _convert_messages(self, messages: List[Message]) -> list:
        """Convert canonical Message list to LangChain message types. Used by generate_with_tools."""
        ...

    @abstractmethod
    def _generate_impl(
        self,
        messages: List[Message],
        trace_id: str,
    ) -> LLMResponse:
        """Provider-specific implementation; called by generate() after input debug log."""
        ...
