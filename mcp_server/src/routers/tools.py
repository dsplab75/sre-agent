"""MCP Tools registration for SRE operations."""

from typing import Any, Dict

import opik
from fastmcp import FastMCP
from fastmcp.server.context import Context

from mcp_server.src.entities.deploys import DeploysResult
from mcp_server.src.entities.incidents import IncidentContext
from mcp_server.src.entities.logs import LogsResult
from mcp_server.src.entities.metrics import MetricsResult
from mcp_server.src.entities.patches import PatchResult
from mcp_server.src.entities.runbooks import Runbook, RunbooksSearchResult
from mcp_server.src.tools.deploys_list import deploys_list as deploys_list_impl
from mcp_server.src.tools.incident_get_context import incident_get_context as incident_get_context_impl
from mcp_server.src.tools.incident_start_context import incident_start_context as incident_start_context_impl
from mcp_server.src.tools.logs_query import logs_query as logs_query_impl
from mcp_server.src.tools.metrics_query import metrics_query as metrics_query_impl
from mcp_server.src.tools.patch_generate import patch_generate as patch_generate_impl
from mcp_server.src.tools.runbooks_get_tool import runbooks_get_tool as runbooks_get_tool_impl
from mcp_server.src.tools.runbooks_search_tool import runbooks_search_tool as runbooks_search_tool_impl
from mcp_server.src.workflows.main_workflow import process_user_query
from mcp_server.src.utils.approval_store import (
    apply_approved_patch as apply_approved_patch_impl,
    create_patch_proposal,
    get_patch_proposal,
    set_patch_approval as set_patch_approval_impl,
)
from mcp_server.src.utils.opik_utils import opik_context


def register_mcp_tools(mcp: FastMCP) -> None:
    """Register all MCP tools with the server instance."""

    @mcp.tool()
    @opik.track(type="tool")
    async def incident_start_context_tool(
        service: str,
        env: str,
        start_time: str,
        end_time: str,
        scenario: str = "bad_deploy",
    ) -> IncidentContext:
        """Open a new incident context."""
        opik_context.update_thread_id()
        return incident_start_context_impl(
            service=service, env=env, start_time=start_time, end_time=end_time, scenario=scenario
        )

    @mcp.tool()
    @opik.track(type="tool")
    async def incident_get_context_tool(context_id: str) -> IncidentContext:
        """Retrieve an existing incident context by ID."""
        opik_context.update_thread_id()
        return incident_get_context_impl(context_id=context_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def logs_query_tool(context_id: str, query: str, limit: int = 200) -> LogsResult:
        """Query structured logs in the incident window."""
        opik_context.update_thread_id()
        return logs_query_impl(context_id=context_id, query=query, limit=limit)

    @mcp.tool()
    @opik.track(type="tool")
    async def metrics_query_tool(context_id: str, metric_name: str) -> MetricsResult:
        """Fetch time-series metrics in the incident window."""
        opik_context.update_thread_id()
        return metrics_query_impl(context_id=context_id, metric_name=metric_name)

    @mcp.tool()
    @opik.track(type="tool")
    async def deploys_list_tool(context_id: str) -> DeploysResult:
        """List recent deployments in the incident window."""
        opik_context.update_thread_id()
        return deploys_list_impl(context_id=context_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def runbooks_search_tool_api(context_id: str, query: str, limit: int = 5) -> RunbooksSearchResult:
        """Search runbooks relevant to the incident."""
        opik_context.update_thread_id()
        return runbooks_search_tool_impl(context_id=context_id, query=query, limit=limit)

    @mcp.tool()
    @opik.track(type="tool")
    async def runbooks_get_tool_api(context_id: str, runbook_id: str) -> Runbook:
        """Get a runbook by ID."""
        opik_context.update_thread_id()
        return runbooks_get_tool_impl(context_id=context_id, runbook_id=runbook_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def patch_generate_tool(original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> PatchResult:
        """Generate a patch diff for remediation/runbook updates."""
        opik_context.update_thread_id()
        return patch_generate_impl(original_text=original_text, updated_text=updated_text, filename=filename)

    @mcp.tool()
    @opik.track(type="tool")
    async def incident_start_context(
        service: str,
        env: str,
        start_time: str,
        end_time: str,
        scenario: str = "bad_deploy",
    ) -> IncidentContext:
        """Canonical alias for incident_start_context_tool."""
        opik_context.update_thread_id()
        return incident_start_context_impl(
            service=service, env=env, start_time=start_time, end_time=end_time, scenario=scenario
        )

    @mcp.tool()
    @opik.track(type="tool")
    async def incident_get_context(context_id: str) -> IncidentContext:
        """Canonical alias for incident_get_context_tool."""
        opik_context.update_thread_id()
        return incident_get_context_impl(context_id=context_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def logs_query(context_id: str, query: str, limit: int = 200) -> LogsResult:
        """Canonical alias for logs_query_tool."""
        opik_context.update_thread_id()
        return logs_query_impl(context_id=context_id, query=query, limit=limit)

    @mcp.tool()
    @opik.track(type="tool")
    async def metrics_query(context_id: str, metric_name: str) -> MetricsResult:
        """Canonical alias for metrics_query_tool."""
        opik_context.update_thread_id()
        return metrics_query_impl(context_id=context_id, metric_name=metric_name)

    @mcp.tool()
    @opik.track(type="tool")
    async def deploys_list(context_id: str) -> DeploysResult:
        """Canonical alias for deploys_list_tool."""
        opik_context.update_thread_id()
        return deploys_list_impl(context_id=context_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def runbooks_search_tool(context_id: str, query: str, limit: int = 5) -> RunbooksSearchResult:
        """Canonical alias for runbooks_search_tool_api."""
        opik_context.update_thread_id()
        return runbooks_search_tool_impl(context_id=context_id, query=query, limit=limit)

    @mcp.tool()
    @opik.track(type="tool")
    async def runbooks_get_tool(context_id: str, runbook_id: str) -> Runbook:
        """Canonical alias for runbooks_get_tool_api."""
        opik_context.update_thread_id()
        return runbooks_get_tool_impl(context_id=context_id, runbook_id=runbook_id)

    @mcp.tool()
    @opik.track(type="tool")
    async def patch_generate(original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> PatchResult:
        """Canonical alias for patch_generate_tool."""
        opik_context.update_thread_id()
        return patch_generate_impl(original_text=original_text, updated_text=updated_text, filename=filename)

    @mcp.tool()
    @opik.track(type="tool")
    async def request_patch_approval(
        filename: str,
        updated_text: str,
        original_text: str = "",
        summary: str | None = None,
    ) -> dict[str, Any]:
        """Register a patch proposal and return an approval gate object."""
        opik_context.update_thread_id()
        proposal = create_patch_proposal(
            filename=filename,
            updated_text=updated_text,
            original_text=original_text,
            summary=summary,
        )
        return {
            "proposal_id": proposal["proposal_id"],
            "approval_required": True,
            "approved": False,
            "status": "pending_human_approval",
            "message": f"Human approval required. Call set_patch_approval with y/n for {proposal['proposal_id']}.",
        }

    @mcp.tool()
    @opik.track(type="tool")
    async def set_patch_approval_status(
        proposal_id: str,
        approved: bool,
        approved_by: str | None = None,
    ) -> dict[str, Any]:
        """Set explicit human approval decision for a patch proposal."""
        opik_context.update_thread_id()
        proposal = set_patch_approval_impl(proposal_id=proposal_id, approved=approved, approved_by=approved_by)
        return {
            "proposal_id": proposal["proposal_id"],
            "approved": proposal["approved"],
            "approval_decision": proposal["approval_decision"],
            "approved_by": proposal["approved_by"],
            "status": "approved_ready_to_apply" if proposal["approved"] else "rejected_do_not_apply",
        }

    @mcp.tool()
    @opik.track(type="tool")
    async def set_patch_approval(
        proposal_id: str,
        approved: bool,
        approved_by: str | None = None,
    ) -> dict[str, Any]:
        """Canonical alias for set_patch_approval_status."""
        opik_context.update_thread_id()
        proposal = set_patch_approval_impl(proposal_id=proposal_id, approved=approved, approved_by=approved_by)
        return {
            "proposal_id": proposal["proposal_id"],
            "approved": proposal["approved"],
            "approval_decision": proposal["approval_decision"],
            "approved_by": proposal["approved_by"],
            "status": "approved_ready_to_apply" if proposal["approved"] else "rejected_do_not_apply",
        }

    @mcp.tool()
    @opik.track(type="tool")
    async def apply_approved_patch_tool(proposal_id: str) -> dict[str, Any]:
        """Apply a patch proposal only if explicit approval has already been recorded."""
        opik_context.update_thread_id()
        proposal = apply_approved_patch_impl(proposal_id=proposal_id)
        return {
            "proposal_id": proposal["proposal_id"],
            "applied": proposal["applied"],
            "applied_at": proposal["applied_at"],
            "applied_path": proposal["applied_path"],
        }

    @mcp.tool()
    @opik.track(type="tool")
    async def apply_approved_patch(proposal_id: str) -> dict[str, Any]:
        """Canonical alias for apply_approved_patch_tool."""
        opik_context.update_thread_id()
        proposal = apply_approved_patch_impl(proposal_id=proposal_id)
        return {
            "proposal_id": proposal["proposal_id"],
            "applied": proposal["applied"],
            "applied_at": proposal["applied_at"],
            "applied_path": proposal["applied_path"],
        }

    @mcp.tool()
    @opik.track(type="tool")
    async def get_patch_approval_status(proposal_id: str) -> dict[str, Any]:
        """Read current approval/apply state for a patch proposal."""
        opik_context.update_thread_id()
        proposal = get_patch_proposal(proposal_id=proposal_id)
        return {
            "proposal_id": proposal["proposal_id"],
            "approved": proposal["approved"],
            "approval_decision": proposal["approval_decision"],
            "approved_by": proposal["approved_by"],
            "applied": proposal["applied"],
            "applied_at": proposal["applied_at"],
            "filename": proposal["filename"],
            "created_at": proposal["created_at"],
            "updated_at": proposal["updated_at"],
        }

    # Backward-compatible aliases for older clients.
    @mcp.tool()
    @opik.track(type="tool")
    async def investigate_incident(
        service: str,
        env: str,
        start_time: str,
        end_time: str,
        scenario: str = "bad_deploy",
    ) -> IncidentContext:
        """Backward-compatible alias for incident_start_context."""
        opik_context.update_thread_id()
        return incident_start_context_impl(
            service=service, env=env, start_time=start_time, end_time=end_time, scenario=scenario
        )

    @mcp.tool()
    @opik.track(type="tool")
    async def get_incident_context(context_id: str) -> Dict[str, Any]:
        """Backward-compatible alias for incident_get_context."""
        opik_context.update_thread_id()
        result = incident_get_context_impl(context_id=context_id)
        return result.model_dump()

    @mcp.tool()
    @opik.track(type="tool")
    async def process_user_query_workflow(user_query: str, ctx: Context) -> dict[str, Any]:
        """
        Run the orchestrator-worker workflow and stream progress updates to MCP clients.

        This is the primary entry point for processing user queries. It orchestrates the workflow
        and provides progress updates to MCP clients. This is the default entry point
        for queries - for example, "Prod checkout is spiking 500s since 14:05 UTC. Start triage for checkout-api"

        Args:
            user_query: The query a SRE Engineer wants to run.
            ctx: The MCP context object.

        Returns:
            Feedback from the orchestrator-worker workflow.

        """

        opik_context.update_thread_id()

        async def progress(payload: dict[str, Any]) -> None:
            progress_value = float(payload.get("progress", 0))
            message = str(payload.get("message", ""))
            await ctx.report_progress(progress=progress_value, total=100.0, message=message)
            await ctx.info(f"{payload.get('stage', 'progress')}: {message}")

        result = await process_user_query(
            user_query=user_query,
            progress_callback=progress,
            render_output=False,
        )
        return result
