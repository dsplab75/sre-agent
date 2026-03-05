# ------------------------------------------------------------------
# Observability tools
# ------------------------------------------------------------------

from mcp_server.src.entities.deploys import DeploysResult, DeployStatus, Deploy
from mcp_server.src.utils.call_mcp import _call_mcp
from loguru import logger


def deploys_list(context_id: str) -> DeploysResult:
    """
    List deployments that occurred within the incident time window.

    Parameters
    ----------
    context_id: Active incident context

    Returns
    -------
    DeploysResult with a list of Deploy objects, newest first.
    """
    logger.debug("deploys_list context_id=%s", context_id)
    raw = _call_mcp("deploys_list", context_id=context_id)

    deploys: list[Deploy] = []
    raw_list = raw if isinstance(raw, list) else raw.get("deploys", raw.get("deployments", []))
    for item in raw_list:
        if isinstance(item, dict):
            deploys.append(Deploy(
                deploy_id=item.get("deploy_id", item.get("id", "")),
                service=item.get("service", ""),
                version=item.get("version", item.get("tag", "")),
                deployed_at=item.get("deployed_at", item.get("timestamp", "")),
                deployed_by=item.get("deployed_by", item.get("author", "unknown")),
                status=DeployStatus(item.get("status", "success")),
                diff_url=item.get("diff_url"),
                commit_sha=item.get("commit_sha", item.get("sha")),
                commit_message=item.get("commit_message", item.get("message")),
            ))

    return DeploysResult(context_id=context_id, deploys=deploys)