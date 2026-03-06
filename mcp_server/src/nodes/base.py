# ---------------------------------------------------------------------------
# Base worker
# ---------------------------------------------------------------------------
from abc import ABC, abstractmethod
from typing import Any

from mcp_server.src.app.ports import SreToolGatewayPort
from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult, WorkerStatus


class BaseWorker(ABC):
    """Each subclass handles exactly one tool name."""

    tool_name: str  # must match Task.tool values from the orchestrator

    def __init__(self, tool_gateway: SreToolGatewayPort):
        self.tool_gateway = tool_gateway

    @abstractmethod
    async def run(self, task: Task, context_id: str) -> WorkerResult:
        ...

    @staticmethod
    def _params(task: Task) -> dict[str, str]:
        return {param.name: param.value for param in task.parameters}

    def _ok(self, task: Task, raw: Any, finding: str) -> WorkerResult:
        return WorkerResult(
            task_id=task.task_id,
            tool=self.tool_name,
            status=WorkerStatus.SUCCESS,
            raw=raw,
            finding=finding,
        )

    def _fail(self, task: Task, error: str) -> WorkerResult:
        return WorkerResult(
            task_id=task.task_id,
            tool=self.tool_name,
            status=WorkerStatus.FAILURE,
            error=error,
        )
