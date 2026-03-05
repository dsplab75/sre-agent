import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class RunbooksSearchWorker(BaseWorker):
    """Search for relevant runbooks by symptom or service."""

    tool_name = "runbooks_search"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        params = self._params(task)
        query = params.get("query", task.description)
        limit = int(params.get("limit", "5"))

        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.runbooks_search_tool,
                context_id=context_id,
                query=query,
                limit=limit,
            )
            results = raw if isinstance(raw, list) else [raw]
            finding = f"Found {len(results)} runbook(s) matching '{query}'" if results else f"No runbooks found for '{query}'"
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
