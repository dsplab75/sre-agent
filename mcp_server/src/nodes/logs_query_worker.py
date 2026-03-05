# ---------------------------------------------------------------------------
# Concrete worker — Logs Query tool
# ---------------------------------------------------------------------------
import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class LogsQueryWorker(BaseWorker):
    """Query structured logs for a service."""

    tool_name = "logs_query"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        params = self._params(task)
        query = params.get("query", f"level:ERROR service:{params.get('service', '')}")
        limit = int(params.get("limit", "200"))

        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.logs_query,
                context_id=context_id,
                query=query,
                limit=limit,
            )
            lines = raw if isinstance(raw, list) else [raw]
            finding = (
                f"Found {len(lines)} log entries matching '{query}'"
                if lines
                else f"No log entries found for query '{query}'"
            )
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
