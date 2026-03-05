# ------------------------------------------------------------------
# Observability tools
# ------------------------------------------------------------------

from mcp_server.src.entities.logs import LogEntry, LogsResult
from mcp_server.src.utils.call_mcp import _call_mcp
from loguru import logger

def logs_query(
        context_id: str,
        query: str,
        limit: int = 200,
    ) -> LogsResult:
        """
        Query structured logs within the incident time window.

        Parameters
        ----------
        context_id: Active incident context
        query:      Lucene-style filter, e.g. "level:ERROR service:checkout-api"
        limit:      Maximum number of log entries to return (default 200)

        Returns
        -------
        LogsResult with a list of LogEntry objects.
        """
        logger.debug("logs_query context_id=%s query=%r limit=%d", context_id, query, limit)
        raw = _call_mcp("logs_query", context_id=context_id, query=query, limit=limit)

        entries: list[LogEntry] = []
        raw_list = raw if isinstance(raw, list) else raw.get("entries", raw.get("logs", []))
        for item in raw_list:
            if isinstance(item, dict):
                entries.append(LogEntry(
                    timestamp=item.get("timestamp", item.get("ts", "")),
                    level=item.get("level", item.get("severity", "INFO")),
                    service=item.get("service", item.get("svc", "")),
                    message=item.get("message", item.get("msg", str(item))),
                    trace_id=item.get("trace_id"),
                    span_id=item.get("span_id"),
                    extra={k: v for k, v in item.items()
                           if k not in {"timestamp", "ts", "level", "severity",
                                        "service", "svc", "message", "msg",
                                        "trace_id", "span_id"}},
                ))
            else:
                entries.append(LogEntry(timestamp="", level="INFO", service="", message=str(item)))

        return LogsResult(context_id=context_id, query=query, total=len(entries), entries=entries)