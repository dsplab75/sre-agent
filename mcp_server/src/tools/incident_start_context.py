# ------------------------------------------------------------------
# Context management
# ------------------------------------------------------------------

from mcp_server.src.entities.incidents import IncidentContext
from mcp_server.src.utils.call_mcp import _call_mcp

from loguru import logger


def incident_start_context(
        service: str,
        env: str,
        start_time: str,
        end_time: str,
        scenario: str = "bad_deploy",
) -> IncidentContext:
    """
    Open an investigation context for an incident.

    Parameters
    ----------
    service:    Target service name, e.g. "checkout-api"
    env:        Environment, e.g. "production" | "staging"
    start_time: ISO-8601 UTC timestamp when the incident began
    end_time:   ISO-8601 UTC timestamp for the end of the observation window
    scenario:   Incident scenario hint — defaults to "bad_deploy"

    Returns
    -------
    IncidentContext with a context_id to pass to all subsequent calls.
    """
    logger.debug("incident_start_context service=%s env=%s", service, env)
    incident_start_context(
        service=service,
        env=env,
        start_time=start_time,
        end_time=end_time,
        scenario=scenario)

    raw = _call_mcp(
        "incident_start_context",
        service=service,
        env=env,
        start_time=start_time,
        end_time=end_time,
        scenario=scenario,
    )
    return IncidentContext(
        context_id=raw.get("context_id", raw.get("id", "")),
        service=service,
        env=env,
        scenario=scenario,
        start_time=start_time,
        end_time=end_time,
        raw=raw,
    )