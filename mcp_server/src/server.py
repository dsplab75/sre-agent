import logging
import sys
from argparse import ArgumentParser
from pathlib import Path

from fastmcp import FastMCP

try:
    from mcp_server.src.config import settings
    from mcp_server.src.routers.prompts import register_mcp_prompts
    from mcp_server.src.routers.resources import register_mcp_resources
    from mcp_server.src.routers.tools import register_mcp_tools
    from mcp_server.src.utils.logging_utils import configure_logging
    from mcp_server.src.utils.opik_utils import configure_opik
except ModuleNotFoundError:
    # Support direct script execution (e.g., Claude MCP launch via file path).
    project_root = Path(__file__).resolve().parents[2]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from mcp_server.src.config import settings
    from mcp_server.src.routers.prompts import register_mcp_prompts
    from mcp_server.src.routers.resources import register_mcp_resources
    from mcp_server.src.routers.tools import register_mcp_tools
    from mcp_server.src.utils.logging_utils import configure_logging
    from mcp_server.src.utils.opik_utils import configure_opik

configure_logging()
logger = logging.getLogger(__name__)


# ============================================================================
# MAIN EXECUTION AND EXPORT FUNCTIONS
# ============================================================================


def create_mcp_server() -> FastMCP:
    """
    Create and configure the MCP server instance.

    This function can be imported to get a configured MCP server
    for use with in-memory transport in clients.

    Returns:
        FastMCP: Configured MCP server instance
    """
    # Create the FastMCP server instance
    mcp = FastMCP(
        name=settings.get_settings().server_name,
        version=settings.get_settings().server_version,
    )

    # Register all MCP endpoints
    register_mcp_tools(mcp)
    register_mcp_resources(mcp)
    register_mcp_prompts(mcp)

    return mcp


if __name__ == "__main__":
    parser = ArgumentParser(description="MCP Server for SRE First Responder Agent")
    parser.add_argument(
        "--transport",
        "-t",
        type=str,
        choices=["stdio", "streamable-http"],
        default="streamable-http",
        help="The transport protocol to use for the MCP server (stdio or streamable-http).",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=8001,
        help="Port number for HTTP transport (default: 8001)",
    )
    args = parser.parse_args()

    # Initialize Opik monitoring for all transports.
    # In stdio mode, avoid printing to stdout to keep the transport clean.
    opik_enabled = configure_opik()
    if args.transport == "stdio":
        if opik_enabled:
            logger.info("Opik monitoring enabled for project: %s", settings.get_settings().opik_project_name)
        else:
            logger.info("Opik monitoring disabled (missing configuration)")
    else:
        if opik_enabled:
            print(f"📊 Opik monitoring enabled for project: {settings.get_settings().opik_project_name}")
        else:
            print("📊 Opik monitoring disabled (missing configuration)")

    mcp = create_mcp_server()

    # Run the server with the specified transport
    if args.transport == "streamable-http":
        mcp.run(transport=args.transport, port=args.port)
    else:
        mcp.run(transport=args.transport, show_banner=False)
