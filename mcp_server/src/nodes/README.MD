"""
SRE Worker Agents
=================
Each worker maps to one SRE Guardian tool.  The TaskRunner dispatches a Task
from the IncidentTriagePlan to the correct worker; the PhaseRunner executes
phases in sequence, parallelising tasks within each phase via asyncio.

Tool signatures (from MCP):
  logs_query(context_id, query, limit=200)
  metrics_query(context_id, metric_name)
  deploys_list(context_id)
  incident_get_context(context_id)
  runbooks_search_tool(context_id, query, limit=5)
  runbooks_get_tool(context_id, runbook_id)
  patch_generate(original_text, updated_text, filename="RUNBOOK.md")

Runtime flags:
  MCP_ENABLE_LOCAL_FALLBACK=true|false
    - true  => use deterministic local mock tool outputs if MCP is unavailable
    - false => surface MCP errors from workers (no local mock fallback)
"""
