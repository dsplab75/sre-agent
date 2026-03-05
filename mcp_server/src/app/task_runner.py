# ---------------------------------------------------------------------------
# Task runner — dispatches a single Task to its worker
# ---------------------------------------------------------------------------
from mcp_server.src.app.worker_registry import WorkerRegistry
from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult, WorkerStatus

from loguru import logger


class TaskRunner:
    def __init__(self, registry: WorkerRegistry, context_id: str) -> None:
        self.registry = registry
        self.context_id = context_id

    async def run_task(self, task: Task, prior_results: dict[str, WorkerResult]) -> WorkerResult:
        # Dependency gate: skip if any upstream task failed
        for dep_id in task.depends_on:
            dep = prior_results.get(dep_id)
            if dep is None or dep.status == WorkerStatus.FAILURE:
                logger.warning("Skipping {} — dependency {} not satisfied", task.task_id, dep_id)
                return WorkerResult(
                    task_id=task.task_id,
                    tool=task.tool,
                    status=WorkerStatus.SKIPPED,
                    finding=f"Skipped: dependency {dep_id} failed or missing",
                )

        worker = self.registry.get(task.tool)
        if worker is None:
            return WorkerResult(
                task_id=task.task_id,
                tool=task.tool,
                status=WorkerStatus.FAILURE,
                error=f"No worker registered for tool '{task.tool}'",
            )

        logger.info("Running {} via {}", task.task_id, task.tool)
        return await worker.run(task, self.context_id)
