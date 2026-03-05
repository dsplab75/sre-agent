"""Local fallback bindings for SRE Guardian tools using sample scenario data."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from difflib import unified_diff
from pathlib import Path
from typing import Any
from uuid import uuid4

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / "data" / "scenarios"
_CONTEXTS: dict[str, dict[str, Any]] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _scenario_names() -> list[str]:
    if not SCENARIOS_DIR.exists():
        return []
    return sorted([p.name for p in SCENARIOS_DIR.iterdir() if p.is_dir()])


def _select_default_scenario() -> str:
    names = _scenario_names()
    configured = os.getenv("SRE_SAMPLE_SCENARIO", "").strip()
    if configured and configured in names:
        return configured
    if "bad_deploy" in names:
        return "bad_deploy"
    return names[0] if names else "bad_deploy"


def _scenario_for_context(context_id: str) -> str:
    if context_id in _CONTEXTS:
        return _CONTEXTS[context_id]["scenario"]

    lowered = context_id.lower()
    for name in _scenario_names():
        if name.lower() in lowered:
            return name
    return _select_default_scenario()


def _scenario_dir(context_id: str) -> Path:
    return SCENARIOS_DIR / _scenario_for_context(context_id)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "runbook"


def _metric_key(metric_name: str, data: dict[str, Any]) -> str | None:
    raw = metric_name.strip()
    alias = {
        "http_response_total": "http_5xx_rate",
        "http_requests_total": "request_rate",
        "http_5xx_rate": "http_5xx_rate",
        "error_rate": "error_rate",
        "request_rate": "request_rate",
        "p95_latency": "p95_latency_ms",
        "latency_p99": "latency_p99",
        "db_connection_pool_utilization": "db_pool_in_use",
        "db_pool_in_use": "db_pool_in_use",
        "payment_gateway_timeout_rate": "payment_gateway_timeout_rate",
    }
    preferred = alias.get(raw, raw)
    if preferred in data:
        return preferred
    lowered = raw.lower()
    for key in data:
        if lowered in key.lower():
            return key
    return next(iter(data), None)


def incident_start_context(
    service: str,
    env: str,
    start_time: str,
    end_time: str,
    scenario: str = "bad_deploy",
) -> dict[str, Any]:
    valid = _scenario_names()
    chosen = scenario if scenario in valid else _select_default_scenario()
    context_id = f"incident-{chosen}-{uuid4().hex[:8]}"
    ctx = {
        "context_id": context_id,
        "service": service,
        "env": env,
        "scenario": chosen,
        "start_time": start_time,
        "end_time": end_time,
    }
    _CONTEXTS[context_id] = ctx
    return ctx


def incident_get_context(context_id: str) -> dict[str, Any]:
    if context_id in _CONTEXTS:
        return _CONTEXTS[context_id]
    scenario = _scenario_for_context(context_id)
    return {
        "context_id": context_id,
        "service": "checkout-api",
        "env": "production",
        "scenario": scenario,
        "start_time": _now_iso(),
        "end_time": _now_iso(),
    }


def logs_query(context_id: str, query: str, limit: int = 200) -> list[dict[str, Any]]:
    logs_path = _scenario_dir(context_id) / "logs.jsonl"
    if not logs_path.exists():
        return []
    entries = _read_jsonl(logs_path)
    q = query.lower()
    if "level:error" in q:
        entries = [e for e in entries if str(e.get("level", "")).lower() == "error"]
    service_match = re.search(r"service:([a-zA-Z0-9_-]+)", q)
    if service_match:
        svc = service_match.group(1)
        entries = [e for e in entries if str(e.get("service", "")).lower() == svc]
    if "status:500" in q:
        entries = [e for e in entries if str(e.get("status", "")) == "500" or "500" in str(e.get("msg", ""))]
    return entries[: max(1, limit)]


def metrics_query(context_id: str, metric_name: str) -> list[dict[str, Any]]:
    metrics_path = _scenario_dir(context_id) / "metrics.json"
    if not metrics_path.exists():
        return []
    data = _read_json(metrics_path)
    if not isinstance(data, dict):
        return []
    key = _metric_key(metric_name, data)
    if not key or not isinstance(data.get(key), list):
        return []
    return [
        {
            "timestamp": point.get("ts", point.get("timestamp", _now_iso())),
            "value": point.get("value", 0),
            "metric_name": key,
        }
        for point in data[key]
        if isinstance(point, dict)
    ]


def deploys_list(context_id: str) -> list[dict[str, Any]]:
    deploys_path = _scenario_dir(context_id) / "deploys.json"
    if not deploys_path.exists():
        return []
    raw = _read_json(deploys_path)
    return raw if isinstance(raw, list) else []


def runbooks_search_tool(context_id: str, query: str, limit: int = 5) -> list[dict[str, Any]]:
    runbooks_path = _scenario_dir(context_id) / "runbooks.md"
    if not runbooks_path.exists():
        return []
    text = runbooks_path.read_text(encoding="utf-8")
    sections = re.findall(r"^##\s+(.+?)\n(.*?)(?=^##\s+|\Z)", text, flags=re.M | re.S)
    q_terms = [t for t in re.findall(r"[a-z0-9_]+", query.lower()) if len(t) > 2]
    results: list[dict[str, Any]] = []
    for title, body in sections:
        snippet = " ".join(line.strip("- ").strip() for line in body.strip().splitlines()[:3]).strip()
        haystack = f"{title}\n{body}".lower()
        hits = sum(1 for term in q_terms if term in haystack)
        score = hits / max(1, len(q_terms))
        results.append(
            {
                "runbook_id": f"rb-{_slug(title)}",
                "title": title.strip(),
                "service": "checkout-api",
                "tags": ["incident", "runbook"],
                "score": round(score, 3),
                "snippet": snippet[:220],
            }
        )
    results.sort(key=lambda x: x.get("score", 0), reverse=True)
    return results[: max(1, limit)]


def runbooks_get_tool(context_id: str, runbook_id: str) -> dict[str, Any]:
    runbooks_path = _scenario_dir(context_id) / "runbooks.md"
    if not runbooks_path.exists():
        return {}
    text = runbooks_path.read_text(encoding="utf-8")
    sections = re.findall(r"^##\s+(.+?)\n(.*?)(?=^##\s+|\Z)", text, flags=re.M | re.S)
    for title, body in sections:
        candidate = f"rb-{_slug(title)}"
        if candidate == runbook_id:
            return {
                "runbook_id": runbook_id,
                "title": title.strip(),
                "service": "checkout-api",
                "content": body.strip(),
                "last_updated": _now_iso(),
                "authors": ["sample-data"],
            }
    return {}


def patch_generate(original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> dict[str, Any]:
    diff = "\n".join(
        unified_diff(
            original_text.splitlines(),
            updated_text.splitlines(),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
            lineterm="",
        )
    )
    return {"diff": diff}


def call_tool(tool_name: str, **kwargs: Any) -> Any:
    dispatch = {
        "incident_start_context": incident_start_context,
        "incident_get_context": incident_get_context,
        "logs_query": logs_query,
        "metrics_query": metrics_query,
        "deploys_list": deploys_list,
        "runbooks_search_tool": runbooks_search_tool,
        "runbooks_get_tool": runbooks_get_tool,
        "patch_generate": patch_generate,
    }
    fn = dispatch.get(tool_name)
    if fn is None:
        raise ValueError(f"Unsupported local fallback tool: {tool_name}")
    return fn(**kwargs)
