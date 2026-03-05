import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class RunbookGetWorker(BaseWorker):
    """Fetch a specific runbook by ID."""

    tool_name = "runbooks_get"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        runbook_id = self._params(task).get("runbook_id", "")

        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.runbooks_get_tool,
                context_id=context_id,
                runbook_id=runbook_id,
            )
            finding = f"Runbook '{runbook_id}' retrieved"
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
