# ------------------------------------------------------------------
# Patch / remediation
# ------------------------------------------------------------------

from mcp_server.src.entities.patches import PatchResult
from mcp_server.src.utils.call_mcp import _call_mcp
from loguru import logger

def patch_generate(
    original_text: str,
    updated_text: str,
    filename: str = "RUNBOOK.md",
) -> PatchResult:
    """
    Generate a unified diff between original and updated text.

    Typically used to produce a rollback diff or a runbook update.

    Parameters
    ----------
    original_text: The current content (e.g. current deployment config)
    updated_text:  The proposed content (e.g. previous stable version)
    filename:      Logical filename for the diff header (default RUNBOOK.md)

    Returns
    -------
    PatchResult with the unified diff and line-change counts.
    """
    logger.debug("patch_generate filename=%s", filename)
    raw = _call_mcp(
        "patch_generate",
        original_text=original_text,
        updated_text=updated_text,
        filename=filename,
    )

    diff = raw.get("diff", raw.get("patch", str(raw))) if isinstance(raw, dict) else str(raw)
    additions = sum(1 for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))
    deletions = sum(1 for line in diff.splitlines() if line.startswith("-") and not line.startswith("---"))

    return PatchResult(filename=filename, diff=diff, additions=additions, deletions=deletions)
