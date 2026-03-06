from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Iterable

from mcp_server.src.app.ports import ApprovalStorePort, LanguageModelPort
from mcp_server.src.entities.incident_triage_plan import IncidentTriagePlan
from mcp_server.src.entities.workers import WorkerResult, WorkerStatus


def _render_runbook(service: str) -> str:
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"""# {service} — Emergency Rollback Runbook

**Service:** {service}
**Severity:** P1
**Last updated:** {date} (auto-generated during incident triage)

## Trigger conditions
- HTTP 5xx rate > 5% for > 2 consecutive minutes
- Telemetry blackout (metrics/logs absent > 3 minutes) around a deploy
- Pager alert for checkout/API failures

## Step 1 — Confirm likely bad deploy
```bash
kubectl rollout history deployment/{service} -n production
```

## Step 2 — Roll back
```bash
kubectl rollout undo deployment/{service} -n production
kubectl rollout status deployment/{service} -n production --timeout=3m
```

## Step 3 — Verify recovery
```bash
kubectl get pods -n production -l app={service}
kubectl logs -n production -l app={service} --tail=50
```
"""


def _summarize_root_cause(results: list[WorkerResult]) -> str:
    findings = " ".join((r.finding or r.error or "").lower() for r in results)
    if "deploy" in findings and ("error" in findings or "5xx" in findings):
        return "Strong correlation between recent deploy activity and elevated error symptoms."
    if "timeout" in findings or "latency" in findings:
        return "Likely dependency or saturation issue (timeouts/latency) causing user-visible failures."
    return "Insufficient direct evidence for a single root cause; continue phased investigation."


def _build_deterministic_report(plan: IncidentTriagePlan, results: list[WorkerResult]) -> tuple[dict, list[str]]:
    report = {
        "incident_summary": plan.incident_summary,
        "severity": str(plan.severity),
        "timeline_utc": [r.executed_at.isoformat().replace("+00:00", "Z") for r in results],
        "evidence_summary": [r.finding or r.error or "" for r in results],
        "root_cause_assessment": _summarize_root_cause(results),
    }
    next_actions = [
        "Review incident report evidence with on-call engineer.",
        "Provide explicit y/n for patch approval.",
        "If approved, ensure rollout checklist is followed before deploy actions.",
    ]
    return report, next_actions


def _extract_json_block(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
    cleaned = re.sub(r"\n?```$", "", cleaned)
    return cleaned.strip()


def _llm_synthesize(
    plan: IncidentTriagePlan,
    results: list[WorkerResult],
    *,
    model_gateway: LanguageModelPort | None,
    model_id: str | None,
    prompt_template: str | None,
) -> tuple[dict, list[str]]:
    if model_gateway is None or model_id is None or prompt_template is None:
        return _build_deterministic_report(plan, results)

    plan_json = json.dumps(plan.model_dump(), indent=2)
    results_json = json.dumps([r.model_dump(mode="json") for r in results], indent=2, default=str)
    prompt = prompt_template.replace("{plan_json}", plan_json).replace("{results_json}", results_json)

    try:
        raw_text = model_gateway.generate_text(
            model_id=model_id,
            prompt=prompt,
        )
        parsed = json.loads(_extract_json_block(raw_text))
        report = {
            "incident_summary": parsed.get("incident_summary", plan.incident_summary),
            "severity": parsed.get("severity", str(plan.severity)),
            "timeline_utc": parsed.get("timeline_utc", []),
            "evidence_summary": parsed.get("evidence_summary", []),
            "root_cause_assessment": parsed.get("root_cause_assessment", _summarize_root_cause(results)),
        }
        next_actions = parsed.get("next_actions", [])
        if not isinstance(next_actions, list):
            next_actions = []
        return report, next_actions
    except Exception:
        return _build_deterministic_report(plan, results)


def _to_actions(results: list[WorkerResult]) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []
    for result in results:
        status = (
            "ok"
            if result.status == WorkerStatus.SUCCESS
            else "empty" if result.status == WorkerStatus.SKIPPED else "error"
        )
        actions.append(
            {
                "task_id": result.task_id,
                "tool": result.tool,
                "status": status,
                "finding": result.finding or result.error or "",
            }
        )
    return actions


def synthesizer(
    plan: IncidentTriagePlan,
    worker_results: Iterable[WorkerResult],
    approval_store: ApprovalStorePort,
    model_gateway: LanguageModelPort | None = None,
    model_id: str | None = None,
    prompt_template: str | None = None,
    human_approval: bool | None = None,
    approved_by: str | None = None,
) -> dict:
    """
    Build incident report + patch proposal and enforce optional human approval.

    - Always creates a patch proposal (approval required by default).
    - If `human_approval` is:
      - None: leaves proposal pending
      - False: records rejection
      - True: records approval and applies patch
    """
    results = list(worker_results)
    service = plan.affected_services[0] if plan.affected_services else "checkout-api"
    runbook_filename = f"runbooks/{service}-rollback.md"
    runbook_content = _render_runbook(service)

    proposal = approval_store.create_patch_proposal(
        filename=runbook_filename,
        updated_text=runbook_content,
        original_text="",
        summary=f"Rollback runbook for {service}",
    )

    approval_state: dict = {
        "proposal_id": proposal["proposal_id"],
        "required": True,
        "approved": False,
        "status": "pending_human_approval",
        "message_to_user": f"Approve patch proposal {proposal['proposal_id']}? Reply y/n.",
    }

    if human_approval is not None:
        decision = approval_store.set_patch_approval(
            proposal_id=proposal["proposal_id"],
            approved=human_approval,
            approved_by=approved_by,
        )
        approval_state["approved"] = decision["approved"]
        approval_state["status"] = "approved_ready_to_apply" if decision["approved"] else "rejected_do_not_apply"
        if human_approval:
            applied = approval_store.apply_approved_patch(proposal_id=proposal["proposal_id"])
            approval_state["applied"] = True
            approval_state["applied_path"] = applied["applied_path"]
            approval_state["applied_at"] = applied["applied_at"]
        else:
            approval_state["applied"] = False

    incident_report, next_actions = _llm_synthesize(
        plan,
        results,
        model_gateway=model_gateway,
        model_id=model_id,
        prompt_template=prompt_template,
    )
    if not next_actions:
        next_actions = [
            "Review incident report evidence with on-call engineer.",
            "Provide explicit y/n for patch approval.",
            "If approved, ensure rollout checklist is followed before deploy actions.",
        ]

    return {
        "incident_summary": incident_report["incident_summary"],
        "severity": incident_report["severity"],
        "incident_report": incident_report,
        "hypotheses": [h.model_dump() for h in plan.hypotheses],
        "actions_taken": _to_actions(results),
        "proposed_patch": {
            "status": "generated",
            "proposal_id": proposal["proposal_id"],
            "filename": runbook_filename,
            "diff_summary": f"New rollback runbook prepared for {service}.",
        },
        "approval_gate": approval_state,
        "next_actions": next_actions,
        "escalation_triggers": plan.escalation_triggers,
    }
