"""MCP Resources registration for dynamic data context."""

import json
from typing import Dict, Any

import opik
from fastmcp import FastMCP

from mcp_server.src.resources.get_memory_usage_resource import get_memory_usage_resource
from mcp_server.src.resources.get_system_status_resource import get_system_status_resource


def register_mcp_resources(mcp: FastMCP) -> None:
    """Register all MCP resources with the server instance."""

    @mcp.resource("system://status")
    @opik.track(type="general", tags=["resource"])
    async def system_status() -> str:
        """Get system status and health information."""
        payload: Dict[str, Any] = await get_system_status_resource()
        return json.dumps(payload, indent=2, sort_keys=True)

    @mcp.resource("system://memory")
    @opik.track(type="general", tags=["resource"])
    async def memory_usage() -> str:
        """Monitor memory usage of the server."""
        payload: Dict[str, Any] = await get_memory_usage_resource()
        return json.dumps(payload, indent=2, sort_keys=True)
