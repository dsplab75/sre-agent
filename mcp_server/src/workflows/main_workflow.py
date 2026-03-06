from mcp_server.src.app.orchestrator import orchestrator
from mcp_server.src.app.phase_runner import PhaseRunner
from mcp_server.src.app.synthesizer import synthesizer
from mcp_server.src.app.worker_registry import WorkerRegistry
from mcp_server.src.config.settings import get_settings
from mcp_server.src.infrastructure.gateways import (
    GeminiLanguageModelGateway,
    PatchApprovalStoreGateway,
    SreGuardianToolGateway,
)
from mcp_server.src.prompts.prompt_orchestrator import prompt_orchestrator
from mcp_server.src.prompts.prompt_synthesizer import prompt_synthesizer
from mcp_server.src.utils import pretty_print
import inspect
from typing import Any, Callable

get_settings()

ProgressCallback = Callable[[dict[str, Any]], Any]


async def _emit_progress(callback: ProgressCallback | None, payload: dict[str, Any]) -> None:
    if callback is None:
        return
    result = callback(payload)
    if inspect.isawaitable(result):
        await result


async def process_user_query(
    user_query: str,
    progress_callback: ProgressCallback | None = None,
    render_output: bool = True,
    human_approval: bool | None = None,
    approved_by: str | None = None,
) -> dict[str, Any]:
    """Process an SRE query using orchestrator -> phased workers and return structured results."""

    await _emit_progress(
        progress_callback,
        {"stage": "start", "progress": 0, "message": "Starting process_user_query"},
    )

    if render_output:
        pretty_print.wrapped(
            text=user_query,
            title="User query"
        )

    # 1. Run orchestrator
    await _emit_progress(
        progress_callback,
        {"stage": "orchestrator", "progress": 20, "message": "Running orchestrator"},
    )
    settings = get_settings()
    llm_gateway = GeminiLanguageModelGateway.from_default_client()
    plan = orchestrator(
        user_query,
        model_gateway=llm_gateway,
        model_id=settings.MODEL_ID,
        prompt_template=prompt_orchestrator,
        enable_offline_fallback=settings.ORCHESTRATOR_ENABLE_OFFLINE_FALLBACK,
    )
    if not plan.task_plan:
        if render_output:
            print("Orchestrator did not return any tasks. Exiting.")
        await _emit_progress(
            progress_callback,
            {"stage": "complete", "progress": 100, "message": "No tasks returned by orchestrator"},
        )
        return {
            "status": "no_tasks",
            "task_count": 0,
            "result_count": 0,
            "plan": plan.model_dump(),
            "results": [],
        }

    await _emit_progress(
        progress_callback,
        {
            "stage": "orchestrator_done",
            "progress": 35,
            "message": f"Orchestrator produced {len(plan.task_plan)} tasks",
            "task_count": len(plan.task_plan),
        },
    )

    # 2. Run workers
    await _emit_progress(
        progress_callback,
        {"stage": "workers", "progress": 50, "message": "Executing worker phases"},
    )
    scenario = settings.SRE_SAMPLE_SCENARIO.strip() or "bad_deploy"
    context_id = f"incident-{scenario.replace(' ', '_')}"
    tool_gateway = SreGuardianToolGateway()
    runner = PhaseRunner(
        plan,
        context_id=context_id,
        registry=WorkerRegistry(tool_gateway),
    )
    results = await runner.execute()

    await _emit_progress(
        progress_callback,
        {
            "stage": "workers_done",
            "progress": 85,
            "message": f"Workers completed with {len(results)} results",
            "result_count": len(results),
        },
    )

    await _emit_progress(
        progress_callback,
        {"stage": "synthesizer", "progress": 92, "message": "Synthesizing incident report and patch proposal"},
    )
    synthesis = synthesizer(
        plan=plan,
        worker_results=results.values(),
        approval_store=PatchApprovalStoreGateway(),
        model_gateway=llm_gateway,
        model_id=settings.MODEL_ID,
        prompt_template=prompt_synthesizer,
        human_approval=human_approval,
        approved_by=approved_by,
    )

    if render_output:
        pretty_print.wrapped(
            text="\n".join(result.model_dump_json(indent=2) for result in results.values()),
            title="Task results"
        )
        pretty_print.wrapped(
            text=str(synthesis),
            title="Synthesized incident report"
        )

    await _emit_progress(
        progress_callback,
        {"stage": "complete", "progress": 100, "message": "Workflow completed"},
    )

    return {
        "status": "ok",
        "context_id": context_id,
        "task_count": len(plan.task_plan),
        "result_count": len(results),
        "plan": plan.model_dump(),
        "results": [result.model_dump() for result in results.values()],
        "synthesis": synthesis,
    }
