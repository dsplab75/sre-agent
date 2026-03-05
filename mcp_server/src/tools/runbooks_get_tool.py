# ------------------------------------------------------------------
# Runbook tools
# ------------------------------------------------------------------

from mcp_server.src.entities.runbooks import Runbook
from mcp_server.src.utils.call_mcp import _call_mcp
from loguru import logger

def runbooks_get_tool(context_id: str, runbook_id: str) -> Runbook:
    """
    Fetch the full content of a specific runbook.

    Parameters
    ----------
    context_id:  Active incident context
    runbook_id:  ID from a RunbookSummary returned by runbooks_search_tool
    """
    logger.debug("runbooks_get context_id=%s runbook_id=%s", context_id, runbook_id)
    raw = _call_mcp("runbooks_get_tool", context_id=context_id, runbook_id=runbook_id)

    return Runbook(
        runbook_id=runbook_id,
        title=raw.get("title", ""),
        service=raw.get("service"),
        content=raw.get("content", raw.get("body", str(raw))),
        last_updated=raw.get("last_updated", raw.get("updated_at")),
        authors=raw.get("authors", raw.get("owners", [])),
    )
