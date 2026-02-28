"""HTTP transport for MCP JSON-RPC."""

import asyncio
from typing import Any

from app.observability.logger import get_logger
from app.tool_platform.transports.base import BaseTransport

logger = get_logger(__name__)


class HttpTransport(BaseTransport):
    """HTTP JSON-RPC transport. No in-process fallback."""

    def __init__(self, base_url: str) -> None:
        self._base_url = (base_url or "").rstrip("/").rstrip("/rpc")
        if not self._base_url:
            raise ValueError("base_url is required for HttpTransport")

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Sync HTTP POST with jsonrpc payload; return result or error dict."""
        return asyncio.run(self._call_async(method, params))

    async def _call_async(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import aiohttp
        payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
        url = f"{self._base_url}/" if not self._base_url.endswith("/") else self._base_url
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as resp:
                    data = await resp.json()
        except Exception as e:
            logger.warning("http_transport call failed", extra={"method": method, "error": str(e)})
            return {"error": str(e)}
        if "error" in data:
            msg = data["error"].get("message", "RPC error")
            return {"error": msg}
        return data.get("result", {})
