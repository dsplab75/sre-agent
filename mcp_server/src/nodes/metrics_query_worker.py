import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class MetricsQueryWorker(BaseWorker):
    """Fetch a time-series metric."""

    tool_name = "metrics_query"

    async def run(self, task: Task, context_id: str) -> WorkerResult:
        params = self._params(task)
        metric_name = params.get("metric") or params.get("metric_name") or "http_response_total"

        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.metrics_query,
                context_id=context_id,
                metric_name=metric_name,
            )
            finding = f"Metric '{metric_name}' retrieved — {len(raw) if isinstance(raw, list) else 1} data point(s)"
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
