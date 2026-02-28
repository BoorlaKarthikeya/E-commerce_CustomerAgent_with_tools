"""Abstract base for LLM providers."""

import logging
from abc import ABC, abstractmethod
from typing import List, TypedDict

from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


class Message(TypedDict):
    """Canonical message for multi-turn conversations."""

    role: str  # "system", "user", "assistant"
    content: str


class LLMResponse(TypedDict):
    """Structured response from an LLM call."""

    content: str
    model: str
    provider: str
    latency_ms: float


class BaseLLMProvider(ABC):
    """Abstract interface for LLM providers."""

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

    @abstractmethod
    def _generate_impl(
        self,
        messages: List[Message],
        trace_id: str,
    ) -> LLMResponse:
        """Provider-specific implementation; called by generate() after input debug log."""
        ...
