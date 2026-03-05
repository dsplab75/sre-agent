from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from difflib import unified_diff
from pathlib import Path
from typing import Any

from mcp_server.src.utils.call_mcp import _call_mcp

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / "data" / "scenarios"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _local_fallback_enabled() -> bool:
    value = os.getenv("MCP_ENABLE_LOCAL_FALLBACK", "true").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _call_or_raise(tool_name: str, **kwargs: Any) -> Any:
    return _call_mcp(tool_name, **kwargs)


def _scenario_names() -> list[str]:
    if not SCENARIOS_DIR.exists():
        return []
    return sorted([p.name for p in SCENARIOS_DIR.iterdir() if p.is_dir()])


def _scenario_for_context(context_id: str) -> str:
    names = _scenario_names()
    if not names:
        return "bad_deploy"

    context = context_id.lower()
    for name in names:
        if name.lower() in context:
            return name

    configured = os.getenv("SRE_SAMPLE_SCENARIO", "").strip()
    if configured in names:
        return configured

    return "bad_deploy" if "bad_deploy" in names else names[0]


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
    if "," in raw:
        raw = raw.split(",")[0].strip()

    alias = {
        "http_response_total": "http_5xx_rate",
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


def logs_query(context_id: str, query: str, limit: int = 200) -> list[dict[str, Any]]:
    try:
        raw = _call_or_raise("logs_query", context_id=context_id, query=query, limit=limit)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    logs_path = _scenario_dir(context_id) / "logs.jsonl"
    if logs_path.exists():
        entries = _read_jsonl(logs_path)
        q = query.lower()
        if "level:error" in q:
            entries = [e for e in entries if str(e.get("level", "")).lower() == "error"]
        service_match = re.search(r"service:([a-zA-Z0-9_-]+)", q)
        if service_match:
            svc = service_match.group(1)
            entries = [e for e in entries if str(e.get("service", "")).lower() == svc]
        return entries[: max(1, limit)]

    service = "checkout-api" if "checkout" in query else "unknown"
    return [{"timestamp": _now_iso(), "level": "ERROR", "service": service, "message": "No logs fixture available"}]


def metrics_query(context_id: str, metric_name: str) -> list[dict[str, Any]]:
    try:
        raw = _call_or_raise("metrics_query", context_id=context_id, metric_name=metric_name)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    metrics_path = _scenario_dir(context_id) / "metrics.json"
    if metrics_path.exists():
        data = _read_json(metrics_path)
        if isinstance(data, dict):
            key = _metric_key(metric_name, data)
            if key and isinstance(data.get(key), list):
                return [
                    {
                        "timestamp": point.get("ts", point.get("timestamp", _now_iso())),
                        "value": point.get("value", 0),
                        "metric_name": key,
                    }
                    for point in data[key]
                    if isinstance(point, dict)
                ]

    return [{"timestamp": _now_iso(), "value": 0, "metric_name": metric_name}]


def deploys_list(context_id: str) -> list[dict[str, Any]]:
    try:
        raw = _call_or_raise("deploys_list", context_id=context_id)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    deploys_path = _scenario_dir(context_id) / "deploys.json"
    if deploys_path.exists():
        raw = _read_json(deploys_path)
        if isinstance(raw, list):
            return raw

    return []


def incident_get_context(context_id: str) -> dict[str, Any]:
    try:
        raw = _call_or_raise("incident_get_context", context_id=context_id)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    scenario = _scenario_for_context(context_id)
    return {
        "context_id": context_id,
        "service": "checkout-api",
        "env": "production",
        "scenario": scenario,
        "start_time": _now_iso(),
        "end_time": _now_iso(),
    }


def runbooks_search_tool(context_id: str, query: str, limit: int = 5) -> list[dict[str, Any]]:
    try:
        raw = _call_or_raise("runbooks_search_tool", context_id=context_id, query=query, limit=limit)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    runbooks_path = _scenario_dir(context_id) / "runbooks.md"
    if runbooks_path.exists():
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

    return []


def runbooks_get_tool(context_id: str, runbook_id: str) -> dict[str, Any]:
    try:
        raw = _call_or_raise("runbooks_get_tool", context_id=context_id, runbook_id=runbook_id)
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

    runbooks_path = _scenario_dir(context_id) / "runbooks.md"
    if runbooks_path.exists():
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

    return {
        "runbook_id": runbook_id,
        "title": "Sample Runbook",
        "service": "checkout-api",
        "content": "No runbook fixture found.",
        "last_updated": _now_iso(),
        "authors": ["sample-data"],
    }


def patch_generate(original_text: str, updated_text: str, filename: str = "RUNBOOK.md") -> dict[str, Any]:
    try:
        raw = _call_or_raise(
            "patch_generate",
            original_text=original_text,
            updated_text=updated_text,
            filename=filename,
        )
        return raw
    except Exception:
        if not _local_fallback_enabled():
            raise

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
