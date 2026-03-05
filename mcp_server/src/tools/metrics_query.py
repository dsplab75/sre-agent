# ------------------------------------------------------------------
# Observability tools
# ------------------------------------------------------------------

from mcp_server.src.entities.metrics import MetricsResult, MetricPoint
from mcp_server.src.utils.call_mcp import _call_mcp
from loguru import logger

def metrics_query(
       context_id: str,
        metric_name: str,
) -> MetricsResult:
    """
    Fetch time-series metric data for the incident window.

    Parameters
    ----------
    context_id:  Active incident context
    metric_name: Metric identifier, e.g. "http_response_total", "db_connection_pool_utilization"

    Returns
    -------
    MetricsResult with a list of MetricPoint objects.
    """
    logger.debug("metrics_query context_id=%s metric=%s", context_id, metric_name)
    raw = _call_mcp("metrics_query", context_id=context_id, metric_name=metric_name)

    points: list[MetricPoint] = []
    raw_list = raw if isinstance(raw, list) else raw.get("data", raw.get("points", []))
    for item in raw_list:
        if isinstance(item, dict):
            points.append(MetricPoint(
                timestamp=item.get("timestamp", item.get("ts", "")),
                value=float(item.get("value", item.get("v", 0))),
                labels={k: v for k, v in item.items()
                        if k not in {"timestamp", "ts", "value", "v"}},
            ))

    return MetricsResult(
        context_id=context_id,
        metric_name=metric_name,
        points=points,
        unit=raw.get("unit") if isinstance(raw, dict) else None,
    )