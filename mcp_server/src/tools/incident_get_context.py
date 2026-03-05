# ------------------------------------------------------------------
# Context management
# ------------------------------------------------------------------

from mcp_server.src.entities.incidents import IncidentContext

from loguru import logger

from mcp_server.src.utils.call_mcp import _call_mcp


def incident_get_context(context_id: str) -> IncidentContext:
    """
    Retrieve an existing incident context by ID.

    Parameters
    ----------
    context_id: ID returned by incident_start_context
    """
    logger.debug("incident_get_context context_id=%s", context_id)
    raw = _call_mcp("incident_get_context", context_id=context_id)
    return IncidentContext(
        context_id=context_id,
        service=raw.get("service", ""),
        env=raw.get("env", ""),
        scenario=raw.get("scenario", ""),
        start_time=raw.get("start_time", ""),
        end_time=raw.get("end_time", ""),
        raw=raw,
    )