"""HTTP transport for MCP JSON-RPC. Establishes session (initialize + notifications/initialized) before tools/list."""

import asyncio
from typing import Any

from app.observability.logger import get_logger, log_structured
from app.tool_platform.transports.base import BaseTransport

logger = get_logger(__name__)

MCP_PROTOCOL_VERSION = "2025-03-26"


class HttpTransport(BaseTransport):
    """HTTP JSON-RPC transport for MCP. Establishes session before first call."""

    def __init__(self, base_url: str, path: str = "/mcp", protocol_version: str = MCP_PROTOCOL_VERSION) -> None:
        base = (base_url or "").rstrip("/")
        if not base:
            raise ValueError("base_url is required for HttpTransport")
        self._url = f"{base}{path}" if path.startswith("/") else f"{base}/{path}"
        self._protocol_version = protocol_version
        self._session_id: str | None = None
        self._session_error: str | None = None

    def _ensure_session(self) -> bool:
        """Establish MCP session: initialize → notifications/initialized. Returns True if ready."""
        if self._session_error:
            return False
        if self._session_id:
            return True
        result = asyncio.run(self._establish_session_async())
        return result

    async def _establish_session_async(self) -> bool:
        """Perform initialize + notifications/initialized handshake."""
        import aiohttp

        init_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "clientInfo": {"name": "escalation-agent", "version": "1.0.0"},
                "capabilities": {"roots": {"listChanged": True}, "sampling": {}},
                "protocolVersion": self._protocol_version,
            },
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self._url,
                    json=init_payload,
                    headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
                ) as resp:
                    session_id = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                    if not session_id:
                        text = await resp.text()
                        self._session_error = f"initialize: no Mcp-Session-Id in headers, status={resp.status}, url={self._url}"
                        logger.warning("mcp_session_init_failed", extra={"error": self._session_error, "body": text[:200]})
                        return False
                    self._session_id = session_id.strip()

                # Step 2: notifications/initialized
                notif_payload = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
                async with session.post(
                    self._url,
                    json=notif_payload,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                        "Mcp-Session-Id": self._session_id,
                    },
                ) as _:
                    pass
                log_structured(logger, "mcp_session_established", extra={"url": self._url})
                return True
        except Exception as e:
            self._session_error = str(e)
            logger.warning("mcp_session_init_failed", extra={"error": self._session_error, "url": self._url})
            return False

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Sync HTTP POST with jsonrpc payload. Establishes session on first call."""
        if not self._ensure_session():
            return {"error": self._session_error or "Session not established"}
        return asyncio.run(self._call_async(method, params))

    def _parse_sse_or_json(self, text: str, content_type: str | None) -> dict[str, Any] | None:
        """Parse response: JSON directly, or SSE (event: message\\ndata: {...})."""
        import json as _json
        if content_type and "application/json" in (content_type or ""):
            try:
                return _json.loads(text)
            except _json.JSONDecodeError:
                pass
        # SSE format: event: message\ndata: {...}
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    return _json.loads(line[5:].strip())
                except _json.JSONDecodeError:
                    continue
        return None

    async def _call_async(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import aiohttp

        payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self._url, json=payload, headers=headers) as resp:
                    text = await resp.text()
                    if resp.status != 200:
                        return {"error": f"{resp.status}, message='{text[:200]}', url='{self._url}'"}
                    data = self._parse_sse_or_json(text, resp.content_type)
                    if data is None:
                        return {"error": f"Could not parse response as JSON or SSE, url='{self._url}'"}
        except Exception as e:
            logger.warning("http_transport call failed", extra={"method": method, "error": str(e), "url": self._url})
            return {"error": str(e)}
        if "error" in data:
            msg = data["error"].get("message", "RPC error")
            return {"error": msg}
        return data.get("result", {})
