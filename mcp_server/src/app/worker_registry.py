# ---------------------------------------------------------------------------
# Worker registry
# ---------------------------------------------------------------------------
from mcp_server.src.nodes.base import BaseWorker
from mcp_server.src.nodes.deploy_list_worker import DeploysListWorker
from mcp_server.src.nodes.incident_context_worker import IncidentContextWorker
from mcp_server.src.nodes.logs_query_worker import LogsQueryWorker
from mcp_server.src.nodes.metrics_query_worker import MetricsQueryWorker
from mcp_server.src.nodes.patch_generate_worker import PatchGenerateWorker
from mcp_server.src.nodes.runbook_get_worker import RunbookGetWorker
from mcp_server.src.nodes.runbooks_search_worker import RunbooksSearchWorker


class WorkerRegistry:
    """Maps tool names → worker instances.  Add new workers here."""

    _workers: dict[str, BaseWorker] = {}

    def __init__(self) -> None:
        for worker in [
            LogsQueryWorker(),
            MetricsQueryWorker(),
            DeploysListWorker(),
            IncidentContextWorker(),
            RunbooksSearchWorker(),
            RunbookGetWorker(),
            PatchGenerateWorker(),
        ]:
            self._workers[worker.tool_name] = worker

    def get(self, tool_name: str) -> BaseWorker | None:
        return self._workers.get(tool_name)

    def register(self, worker: BaseWorker) -> None:
        """Extend the registry at runtime with a custom worker."""
        self._workers[worker.tool_name] = worker