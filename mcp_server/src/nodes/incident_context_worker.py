import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class IncidentContextWorker(BaseWorker):
    """Retrieve prior incident history and context."""

    tool_name = "incident_get_context"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.incident_get_context,
                context_id=context_id,
            )
            finding = "Incident context retrieved successfully"
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
