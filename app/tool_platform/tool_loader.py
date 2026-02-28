"""Single entry point for loading all tools. Used by reasoning_node only."""

from app.observability.logger import get_logger
from app.tool_platform.registry import ToolRegistry

logger = get_logger(__name__)


class ToolLoader:
    """Load all tools from config (MCP + python_tools). No hardcoded tool names."""

    def __init__(self, config_path: str | None = None) -> None:
        self._config_path = config_path
        self._registry = ToolRegistry(config_path)

    def load_all_tools(self, state: dict | None = None) -> list:
        """Return unified list of StructuredTools. state is passed for python_tools with bind_state_keys."""
        tools = self._registry.load_tools(state=state)
        logger.info("tool_loader load_all_tools", extra={"count": len(tools), "names": [t.name for t in tools]})
        return tools
