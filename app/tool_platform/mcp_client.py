"""MCP client: transport-based, no in-process fallback. Uses server_config dict."""

import json
from typing import Any

from langchain_core.tools import StructuredTool

from app.observability.logger import get_logger, log_structured
from app.tool_platform.transports.base import BaseTransport
from app.tool_platform.transports.http_transport import HttpTransport

logger = get_logger(__name__)


def _schema_to_pydantic_model(tool_name: str, schema: dict[str, Any]) -> Any:
    """Build Pydantic BaseModel from JSON Schema-like dict. Fully dynamic from config."""
    from pydantic import create_model
    if not schema or not schema.get("properties"):
        return None
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    type_map = {"string": str, "number": float, "integer": int, "boolean": bool, "array": list, "object": dict}
    fields = {}
    for key, spec in props.items():
        if not isinstance(spec, dict):
            continue
        typ = type_map.get(spec.get("type"), str)
        default = ... if key in required else None
        fields[key] = (typ, default)
    if not fields:
        return None
    try:
        safe_name = "".join(c if c.isalnum() else "_" for c in tool_name)
        return create_model(f"{safe_name}_Input", **fields)
    except Exception:
        return None


class McpClient:
    """
    Connect to MCP server via transport. Accepts server_config dict.
    No in-process fallback; no import of app.mcp.server.
    """

    def __init__(self, server_config: dict[str, Any]) -> None:
        if not server_config:
            raise ValueError("server_config is required")
        self._config = dict(server_config)
        base_url = (self._config.get("base_url") or "").strip()
        if not base_url:
            raise ValueError("server_config must include base_url")
        self._transport: BaseTransport = HttpTransport(base_url)
        log_structured(
            logger,
            "mcp_server_connected",
            extra={"base_url": base_url, "name": self._config.get("name", "default")},
        )

    def list_tools(self) -> list[dict[str, Any]]:
        """Return tool definitions from server via transport."""
        result = self._transport.call("list_tools", {})
        if "error" in result:
            logger.warning("mcp_client list_tools failed", extra={"error": result["error"]})
            return []
        return result if isinstance(result, list) else []

    def execute_tool(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        """Execute tool via transport; return dict."""
        log_structured(logger, "tool_invoked", extra={"tool": name, "params_keys": list(params.keys())})
        result = self._transport.call("execute_tool", {"name": name, "params": params})
        log_structured(
            logger,
            "tool_result_received",
            extra={"tool": name, "has_error": "error" in result if isinstance(result, dict) else False},
        )
        return result if isinstance(result, dict) else {"result": result}

    def get_structured_tools(self) -> list[StructuredTool]:
        """Return LangChain StructuredTool list; args_schema from parameters_schema."""
        tools_def = self.list_tools()
        result = []
        for td in tools_def:
            name = td.get("name", "")
            desc = td.get("description", "")
            schema = td.get("parameters_schema", {})

            def _make_invoke(n: str):
                def _invoke(**kwargs: Any) -> str:
                    out = self.execute_tool(n, kwargs)
                    return json.dumps(out) if isinstance(out, dict) else str(out)
                return _invoke

            args_schema = _schema_to_pydantic_model(name, schema)
            result.append(StructuredTool.from_function(
                name=name,
                description=desc,
                func=_make_invoke(name),
                args_schema=args_schema,
            ))
            log_structured(logger, "tool_registered", extra={"tool": name, "source": "mcp"})
        return result
