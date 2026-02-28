"""Tool registry: load tools_config.json, aggregate MCP + python_tools as StructuredTools."""

import asyncio
import importlib
import json
from pathlib import Path
from typing import Any

from langchain_core.tools import StructuredTool

from app.observability.logger import get_logger, log_structured
from app.tool_platform.mcp_client import McpClient, _schema_to_pydantic_model

logger = get_logger(__name__)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "tools_config.json"


def _wrap_python_tool(
    name: str,
    description: str,
    func: Any,
    parameters_schema: dict[str, Any],
    state: dict[str, Any] | None,
    bind_state_keys: list[str] | None,
) -> StructuredTool:
    """Wrap a Python callable as StructuredTool; optionally bind state keys as first args."""
    schema = parameters_schema or {}
    args_schema = _schema_to_pydantic_model(name, schema)

    if bind_state_keys and state:
        bound_values = [state.get(k) for k in bind_state_keys]

        def _invoke(**kwargs: Any) -> str:
            import json as _json
            log_structured(logger, "tool_invoked", extra={"tool": name, "params_keys": list(kwargs.keys())})
            try:
                if asyncio.iscoroutinefunction(func):
                    result = asyncio.run(func(*bound_values, **kwargs))
                else:
                    result = func(*bound_values, **kwargs)
            except Exception as e:
                logger.exception("registry python_tool failed: %s", e)
                result = {"error": str(e)}
            log_structured(logger, "tool_result_received", extra={"tool": name, "has_error": isinstance(result, dict) and "error" in result})
            return _json.dumps(result) if isinstance(result, dict) else str(result)
    else:
        def _invoke(**kwargs: Any) -> str:
            import json as _json
            log_structured(logger, "tool_invoked", extra={"tool": name, "params_keys": list(kwargs.keys())})
            try:
                if asyncio.iscoroutinefunction(func):
                    result = asyncio.run(func(**kwargs))
                else:
                    result = func(**kwargs)
            except Exception as e:
                logger.exception("registry python_tool failed: %s", e)
                result = {"error": str(e)}
            log_structured(logger, "tool_result_received", extra={"tool": name, "has_error": isinstance(result, dict) and "error" in result})
            return _json.dumps(result) if isinstance(result, dict) else str(result)

    return StructuredTool.from_function(
        name=name,
        description=description,
        func=_invoke,
        args_schema=args_schema,
    )


class ToolRegistry:
    """
    Load tools_config.json; for each enabled mcp_server create McpClient and load tools;
    for each enabled python_tool load via importlib and wrap as StructuredTool.
    Aggregate and return unified list. No domain-specific logic.
    """

    def __init__(self, config_path: str | Path | None = None) -> None:
        self._config_path = Path(config_path or _DEFAULT_CONFIG_PATH)
        self._config: dict[str, Any] = {}

    def _load_config(self) -> None:
        with open(self._config_path, "r") as f:
            self._config = json.load(f)
        log_structured(
            logger,
            "tool_registry_loaded",
            extra={
                "config_path": str(self._config_path),
                "mcp_servers": len(self._config.get("mcp_servers", [])),
                "python_tools": len(self._config.get("python_tools", [])),
            },
        )

    def load_tools(self, state: dict[str, Any] | None = None) -> list[StructuredTool]:
        """
        Load all enabled tools: MCP (via transport) + python_tools (importlib).
        state is used to bind values for python_tools with bind_state_keys (e.g. user_id).
        """
        self._load_config()
        tools: list[StructuredTool] = []

        for server_cfg in self._config.get("mcp_servers", []):
            if not server_cfg.get("enabled", True):
                continue
            base_url = (server_cfg.get("base_url") or "").strip()
            if not base_url:
                logger.warning("mcp_server missing base_url", extra={"name": server_cfg.get("name")})
                continue
            try:
                client = McpClient(server_cfg)
                structured = client.get_structured_tools()
                tools.extend(structured)
            except Exception as e:
                logger.exception("mcp_server load failed: %s", e)

        for pt in self._config.get("python_tools", []):
            if not pt.get("enabled", True):
                continue
            name = pt.get("name", "")
            module_name = pt.get("module", "")
            func_name = pt.get("function", "")
            description = pt.get("description", "")
            parameters_schema = pt.get("parameters_schema") or {}
            bind_state_keys = pt.get("bind_state_keys") or []
            if not name or not module_name or not func_name:
                logger.warning("python_tool missing name/module/function", extra={"tool": name or module_name})
                continue
            try:
                mod = importlib.import_module(module_name)
                func = getattr(mod, func_name)
            except (ImportError, AttributeError) as e:
                logger.warning("python_tool import failed: %s", e, extra={"tool": name, "module": module_name})
                continue
            try:
                structured = _wrap_python_tool(
                    name=name,
                    description=description,
                    func=func,
                    parameters_schema=parameters_schema,
                    state=state,
                    bind_state_keys=bind_state_keys if bind_state_keys else None,
                )
                tools.append(structured)
                log_structured(logger, "tool_registered", extra={"tool": name, "source": "python"})
            except Exception as e:
                logger.exception("python_tool wrap failed: %s", e, extra={"tool": name})

        return tools
