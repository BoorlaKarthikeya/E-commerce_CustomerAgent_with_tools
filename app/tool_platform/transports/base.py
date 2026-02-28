"""Abstract transport for MCP JSON-RPC. Agent-agnostic."""

from abc import ABC, abstractmethod
from typing import Any


class BaseTransport(ABC):
    """Transport abstraction: call(method, params) -> result dict."""

    @abstractmethod
    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Send JSON-RPC request; return result dict or error dict."""
        ...
