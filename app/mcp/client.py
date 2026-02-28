"""MCP client: connect via HTTP (JSON-RPC) or in-process; list_tools, execute_tool; wrap as LangChain StructuredTool from config only."""

import asyncio
import json
from typing import Any

from app.observability.logger import get_logger

logger = get_logger(__name__)


def _schema_to_pydantic_model(tool_name: str, schema: dict[str, Any]) -> Any:
    """Build a Pydantic BaseModel from a JSON Schema-like dict (properties + required). Fully dynamic from config."""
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
    Connect to MCP server via HTTP (base_url) or in-process (server instance).
    list_tools() / execute_tool() load tools dynamically; get_structured_tools() returns LangChain tools.
    """

    def __init__(self, base_url: str | None = None, server: Any = None) -> None:
        self._base_url = (base_url or "").rstrip("/")
        self._server = server
        if not self._base_url and not self._server:
            from app.mcp.server import McpServer
            self._server = McpServer()
            logger.info("mcp_client using in-process server (no base_url)")

    async def _list_tools_async(self) -> list[dict[str, Any]]:
        if self._server:
            return self._server.list_tools()
        async with await __import__("aiohttp").ClientSession() as session:
            payload = {"jsonrpc": "2.0", "method": "list_tools", "params": {}, "id": 1}
            async with session.post(f"{self._base_url}/", json=payload) as resp:
                data = await resp.json()
                if "error" in data:
                    raise RuntimeError(data["error"].get("message", "list_tools failed"))
                return data.get("result", [])

    async def _execute_tool_async(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        if self._server:
            return await self._server.execute_tool(name, params)
        async with await __import__("aiohttp").ClientSession() as session:
            payload = {"jsonrpc": "2.0", "method": "execute_tool", "params": {"name": name, "params": params}, "id": 2}
            async with session.post(f"{self._base_url}/", json=payload) as resp:
                data = await resp.json()
                if "error" in data:
                    return {"error": data["error"].get("message", "execute_tool failed")}
                return data.get("result", {})

    def list_tools(self) -> list[dict[str, Any]]:
        """Sync wrapper: return tool definitions from server."""
        return asyncio.run(self._list_tools_async())

    def execute_tool(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        """Sync wrapper: execute tool and return result."""
        return asyncio.run(self._execute_tool_async(name, params))

    def get_structured_tools(self):
        """Return list of LangChain StructuredTool from config only; args_schema built from parameters_schema."""
        from langchain_core.tools import StructuredTool

        tools_def = self.list_tools()
        result = []
        for td in tools_def:
            name = td.get("name", "")
            desc = td.get("description", "")
            schema = td.get("parameters_schema", {})

            def _make_invoke(n: str):
                def _invoke(**kwargs: Any) -> str:
                    logger.info("mcp_client tool invocation", extra={"tool": n, "params": list(kwargs.keys())})
                    out = self.execute_tool(n, kwargs)
                    logger.info("mcp_client tool result", extra={"tool": n, "has_error": "error" in out if isinstance(out, dict) else False})
                    return json.dumps(out) if isinstance(out, dict) else str(out)
                return _invoke

            args_schema = _schema_to_pydantic_model(name, schema)

            result.append(StructuredTool.from_function(
                name=name,
                description=desc,
                func=_make_invoke(name),
                args_schema=args_schema,
            ))
        logger.info("mcp_client structured tools loaded", extra={"count": len(result), "names": [t.name for t in result]})
        return result
