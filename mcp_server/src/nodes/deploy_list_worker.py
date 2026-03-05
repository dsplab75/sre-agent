import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class DeploysListWorker(BaseWorker):
    """List recent deployments for a service."""

    tool_name = "deploys_list"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.deploys_list,
                context_id=context_id,
            )
            deploys = raw if isinstance(raw, list) else [raw]
            service = self._params(task).get("service", "unknown")
            finding = (
                f"Found {len(deploys)} recent deploy(s) for {service}"
                if deploys
                else f"No recent deploys found for {service}"
            )
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
