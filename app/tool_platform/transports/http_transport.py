"""HTTP transport for MCP JSON-RPC."""

import asyncio
from typing import Any

from app.observability.logger import get_logger
from app.tool_platform.transports.base import BaseTransport

logger = get_logger(__name__)


class HttpTransport(BaseTransport):
    """HTTP JSON-RPC transport for MCP. POSTs to base_url/rpc by default."""

    def __init__(self, base_url: str, path: str = "/rpc") -> None:
        base = (base_url or "").rstrip("/")
        if not base:
            raise ValueError("base_url is required for HttpTransport")
        self._url = f"{base}{path}" if path.startswith("/") else f"{base}/{path}"
        self._path = path

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Sync HTTP POST with jsonrpc payload; return result or error dict."""
        return asyncio.run(self._call_async(method, params))

    async def _call_async(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import aiohttp
        payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self._url, json=payload) as resp:
                    if resp.content_type and "application/json" not in resp.content_type:
                        text = await resp.text()
                        return {"error": f"{resp.status}, message='{text[:200]}', url='{self._url}'"}
                    data = await resp.json()
        except Exception as e:
            logger.warning("http_transport call failed", extra={"method": method, "error": str(e), "url": self._url})
            return {"error": str(e)}
        if "error" in data:
            msg = data["error"].get("message", "RPC error")
            return {"error": msg}
        return data.get("result", {})
