import asyncio

from mcp_server.src.entities.tasks import Task
from mcp_server.src.entities.workers import WorkerResult
from mcp_server.src.nodes.base import BaseWorker


class PatchGenerateWorker(BaseWorker):
    """Generate a hotfix or rollback diff."""

    tool_name = "patch_generate"

    async def run(self, task: Task, context_id: str) -> WorkerResult:  # noqa: ARG002
        params = self._params(task)
        original = params.get("original_text", "")
        updated = params.get("updated_text", "")
        filename = params.get("filename", "RUNBOOK.md")

        try:
            from mcp_server.src.mcp_tools import sre_guardian

            raw = await asyncio.to_thread(
                sre_guardian.patch_generate,
                original_text=original,
                updated_text=updated,
                filename=filename,
            )
            finding = f"Patch generated for '{filename}'"
            return self._ok(task, raw, finding)
        except Exception as exc:
            return self._fail(task, str(exc))
