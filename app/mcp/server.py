"""Generic MCP server: async JSON-RPC, list_tools and execute_tool; loads tools from tools_config.json."""

import importlib
import json
from pathlib import Path
from typing import Any

from app.observability.logger import get_logger

logger = get_logger(__name__)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "tools_config.json"


def create_app(server: "McpServer | None" = None) -> Any:
    """Create aiohttp app for HTTP JSON-RPC (list_tools, execute_tool)."""
    import aiohttp.web as web
    srv = server or McpServer()

    async def handle_rpc(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception as e:
            return web.json_response({"jsonrpc": "2.0", "error": {"code": -32700, "message": str(e)}, "id": None})
        req_id = body.get("id")
        method = body.get("method", "")
        params = body.get("params") or {}
        try:
            if method == "list_tools":
                result = srv.list_tools()
            elif method == "execute_tool":
                name = params.get("name", "")
                tool_params = params.get("params", {})
                result = await srv.execute_tool(name, tool_params)
            else:
                return web.json_response({"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Method not found: {method}"}, "id": req_id})
            return web.json_response({"jsonrpc": "2.0", "result": result, "id": req_id})
        except Exception as e:
            logger.exception("mcp_server rpc error: %s", e)
            return web.json_response({"jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}, "id": req_id})

    app = web.Application()
    app.router.add_post("/", handle_rpc)
    app.router.add_post("/rpc", handle_rpc)
    return app


class McpServer:
    """
    Dynamically loads tools from tools_config.json (enabled only).
    list_tools() -> tool definitions; execute_tool(name, params) -> runs via importlib (async).
    """

    def __init__(self, config_path: str | Path | None = None) -> None:
        path = config_path or _DEFAULT_CONFIG_PATH
        self._config_path = Path(path)
        self._tools_config: list[dict[str, Any]] = []
        self._load_config()

    def _load_config(self) -> None:
        with open(self._config_path, "r") as f:
            data = json.load(f)
        all_tools = data.get("tools", [])
        self._tools_config = [t for t in all_tools if t.get("enabled", True)]
        logger.info("mcp_server tools loaded", extra={"count": len(self._tools_config), "tools": [t["name"] for t in self._tools_config]})

    def list_tools(self) -> list[dict[str, Any]]:
        """Return list of enabled tool definitions from config (name, description, parameters_schema). No per-tool logic."""
        return [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters_schema": t.get("parameters_schema") or {},
            }
            for t in self._tools_config
        ]

    async def execute_tool(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        """Load module and function via importlib, invoke (async), return result."""
        tool = next((t for t in self._tools_config if t["name"] == name), None)
        if not tool:
            logger.warning("mcp_server execute_tool unknown tool", extra={"name": name})
            return {"error": f"Unknown tool: {name}"}
        module_name = tool.get("module", "")
        func_name = tool.get("function", "")
        if not module_name or not func_name:
            return {"error": "Tool missing module or function"}
        try:
            mod = importlib.import_module(module_name)
            func = getattr(mod, func_name)
        except (ImportError, AttributeError) as e:
            logger.exception("mcp_server execute_tool load failed: %s", e)
            return {"error": str(e)}
        try:
            logger.info("mcp_server execute_tool invoking", extra={"tool": name, "params_keys": list(params.keys())})
            result = await func(**params)
            logger.info("mcp_server execute_tool result", extra={"tool": name, "result_keys": list(result.keys()) if isinstance(result, dict) else []})
            return result if isinstance(result, dict) else {"result": result}
        except Exception as e:
            logger.exception("mcp_server execute_tool failed: %s", e)
            return {"error": str(e)}
