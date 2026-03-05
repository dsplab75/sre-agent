"""MCP Prompts registration for adaptive conversation starters."""
import opik
from fastmcp import FastMCP

from mcp_server.src.prompts.sre_instructions_prompt import full_sre_instructions_prompt
from mcp_server.src.utils.opik_utils import opik_context


def register_mcp_prompts(mcp: FastMCP) -> None:
    """Register all MCP prompts with the server instance."""

    @mcp.prompt()
    @opik.track(type="general")
    async def sre_triage_execution_prompt(user_query: str, context_id: str | None = None) -> str:
        """Primary executable SRE MCP prompt for incident triage."""

        opik_context.initialize_thread_id()

        return await full_sre_instructions_prompt(user_query=user_query, context_id=context_id)
