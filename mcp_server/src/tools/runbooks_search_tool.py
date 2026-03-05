# ------------------------------------------------------------------
# Runbook tools
# ------------------------------------------------------------------
from mcp_server.src.entities.runbooks import RunbooksSearchResult, RunbookSummary
from loguru import logger

from mcp_server.src.utils.call_mcp import _call_mcp


def runbooks_search_tool(
    context_id: str,
    query: str,
    limit: int = 5,
) -> RunbooksSearchResult:
    """
    Search for runbooks relevant to the current incident.

    Parameters
    ----------
    context_id: Active incident context
    query:      Natural-language search, e.g. "checkout-api 500 error triage"
    limit:      Maximum results to return (default 5)

    Returns
    -------
    RunbooksSearchResult with ranked RunbookSummary items.
    """
    logger.debug("runbooks_search context_id=%s query=%r", context_id, query)
    raw = _call_mcp("runbooks_search_tool", context_id=context_id, query=query, limit=limit)

    results: list[RunbookSummary] = []
    raw_list = raw if isinstance(raw, list) else raw.get("results", raw.get("runbooks", []))
    for item in raw_list:
        if isinstance(item, dict):
            results.append(RunbookSummary(
                runbook_id=item.get("runbook_id", item.get("id", "")),
                title=item.get("title", ""),
                service=item.get("service"),
                tags=item.get("tags", []),
                relevance_score=item.get("score", item.get("relevance_score")),
                snippet=item.get("snippet", item.get("description")),
            ))

    return RunbooksSearchResult(context_id=context_id, query=query, results=results)