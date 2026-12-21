"""FastMCP Client helper for invoking MCP tools from the Streamlit dashboard."""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

from fastmcp import Client

from mcp_trading_analyst.mcp_server.server import mcp as local_mcp


def _extract_payload(result: Any) -> Any:
    """Best-effort extraction of structured JSON data from a FastMCP CallToolResult."""
    structured = getattr(result, "structured_content", None) or getattr(result, "data", None)
    if structured is not None:
        return structured
    content = getattr(result, "content", None) or []
    for item in content:
        text = getattr(item, "text", None)
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"text": text}
    return {"raw": str(result)}


async def _call_tool_async(tool_name: str, arguments: dict[str, Any], server_url: str | None) -> Any:
    target: Any = server_url or local_mcp
    async with Client(target) as client:
        result = await client.call_tool(tool_name, arguments)
        return _extract_payload(result)


def call_mcp_tool(
    tool_name: str,
    arguments: dict[str, Any],
    *,
    server_url: str | None = None,
) -> Any:
    """Synchronously invoke an MCP tool against either a remote HTTP server or in-memory server."""
    url = server_url if server_url is not None else os.getenv("MCP_SERVER_URL")
    return asyncio.run(_call_tool_async(tool_name, arguments, url or None))
