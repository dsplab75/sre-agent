# ---------------------------------------------------------------------------
# Phase runner — executes an IncidentTriagePlan phase-by-phase
# ---------------------------------------------------------------------------
import asyncio

from mcp_server.src.app.task_runner import TaskRunner
from mcp_server.src.app.worker_registry import WorkerRegistry
from mcp_server.src.entities.incident_triage_plan import IncidentTriagePlan
from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult, WorkerStatus

from loguru import logger


class PhaseRunner:
    """
    Executes the full task_plan from an IncidentTriagePlan.

    Phase N tasks run in parallel via asyncio.gather.
    Phase N+1 starts only after all Phase N results are collected.
    Results from all completed tasks are available to later phases
    for dependency resolution.
    """

    def __init__(self, plan: IncidentTriagePlan, context_id: str, registry: WorkerRegistry | None = None) -> None:
        self.plan = plan
        self.context_id = context_id
        self.registry = registry or WorkerRegistry()
        self.runner = TaskRunner(self.registry, context_id)

    async def execute(self) -> dict[str, WorkerResult]:
        all_results: dict[str, WorkerResult] = {}

        # Group tasks by phase
        phases: dict[int, list[Task]] = {}
        for task in self.plan.task_plan:
            phases.setdefault(task.phase, []).append(task)

        for phase_num in sorted(phases):
            tasks = phases[phase_num]
            logger.info("=== Phase {} — {} task(s) ===", phase_num, len(tasks))

            phase_results = await asyncio.gather(
                *[self.runner.run_task(t, all_results) for t in tasks],
                return_exceptions=False,
            )

            for result in phase_results:
                all_results[result.task_id] = result
                icon = "✓" if result.status == WorkerStatus.SUCCESS else ("⚠" if result.status == WorkerStatus.SKIPPED else "✗")
                logger.info("  {} {} — {}", icon, result.task_id, result.finding or result.error)

        return all_results
