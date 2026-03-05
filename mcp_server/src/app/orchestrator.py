import re

from loguru import logger
from google.genai import types

from mcp_server.src.config.settings import get_settings
from mcp_server.src.entities.hypothesis import Hypothesis
from mcp_server.src.entities.incident_triage_plan import IncidentTriagePlan
from mcp_server.src.entities.prior_probability import PriorProbability
from mcp_server.src.entities.severity import Severity
from mcp_server.src.entities.tasks import Task, TaskParameter
from mcp_server.src.prompts.prompt_orchestrator import prompt_orchestrator


def _build_offline_task_plan(query: str) -> IncidentTriagePlan:
    service_match = re.search(r"\bfor\s+([a-zA-Z0-9_-]+)\b", query, flags=re.IGNORECASE)
    service = service_match.group(1) if service_match else "checkout-api"

    since_match = re.search(r"\bsince\s+([0-9]{1,2}:[0-9]{2}\s*UTC)\b", query, flags=re.IGNORECASE)
    since_utc = since_match.group(1).upper().replace(" ", "") if since_match else "incident_start"

    task_plan = [
        Task(
            task_id="T1",
            phase=1,
            description=f"Query {service} error logs around incident start for 5xx spikes and stack traces.",
            tool="logs_query",
            parameters=[
                TaskParameter(name="service", value=service),
                TaskParameter(name="level", value="error"),
                TaskParameter(name="http_status_prefix", value="5"),
                TaskParameter(name="time_range", value=f"{since_utc}-15m_to_now"),
            ],
            hypothesis_ids=["H1", "H2"],
            depends_on=[],
            expected_output="Top recurring exceptions and first-seen timestamp.",
        ),
        Task(
            task_id="T2",
            phase=1,
            description=f"Measure 5xx rate, request volume, and p95 latency for {service}.",
            tool="metrics_query",
            parameters=[
                TaskParameter(name="service", value=service),
                TaskParameter(name="metrics", value="http_5xx_rate,request_rate,p95_latency"),
                TaskParameter(name="time_range", value=f"{since_utc}-30m_to_now"),
            ],
            hypothesis_ids=["H1", "H2", "H3"],
            depends_on=[],
            expected_output="Time-aligned graph of error-rate spike with traffic/latency correlation.",
        ),
        Task(
            task_id="T3",
            phase=1,
            description=f"List recent deploys for {service} and direct dependencies near incident start.",
            tool="deploys_list",
            parameters=[
                TaskParameter(name="service", value=service),
                TaskParameter(name="time_range", value=f"{since_utc}-2h_to_now"),
            ],
            hypothesis_ids=["H1"],
            depends_on=[],
            expected_output="Deploy IDs, commit SHAs, and exact timestamps near first error spike.",
        ),
        Task(
            task_id="T4",
            phase=1,
            description=f"Lookup runbooks and prior incidents for {service} 500 spikes.",
            tool="runbooks_search",
            parameters=[
                TaskParameter(name="service", value=service),
                TaskParameter(name="symptom", value="spiking HTTP 500"),
            ],
            hypothesis_ids=[],
            depends_on=[],
            expected_output="Most relevant runbooks with immediate mitigation/checklist steps.",
        ),
        Task(
            task_id="T5",
            phase=2,
            description="If a suspect deploy is identified, draft rollback patch/diff for fastest safe mitigation.",
            tool="patch_generate",
            parameters=[
                TaskParameter(name="strategy", value="rollback_latest_suspect_deploy"),
                TaskParameter(name="trigger", value="deploy_within_30m_of_error_spike"),
            ],
            hypothesis_ids=["H1"],
            depends_on=["T1", "T2", "T3"],
            expected_output="Rollback patch proposal with risk notes and expected recovery signal.",
        ),
    ]

    return IncidentTriagePlan(
        incident_summary=f"Checkout incident triage fallback for {service}",
        severity=Severity.P1,
        affected_services=[service],
        hypotheses=[
            Hypothesis(id="H1", description="Recent deploy introduced a regression", prior_probability=PriorProbability.HIGH),
            Hypothesis(
                id="H2",
                description="Downstream dependency failure is propagating 500s",
                prior_probability=PriorProbability.MEDIUM,
            ),
            Hypothesis(
                id="H3",
                description="Traffic or saturation spike is causing overload-related 500s",
                prior_probability=PriorProbability.MEDIUM,
            ),
        ],
        task_plan=task_plan,
        escalation_triggers=["5xx rate >50% for 5+ minutes", "customer checkout failure across regions"],
        time_box_minutes=20,
    )


def orchestrator(query: str) -> IncidentTriagePlan:
    """Break down a query into structured triage tasks."""
    prompt = prompt_orchestrator.format(query=query)
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=IncidentTriagePlan,
    )

    settings = get_settings()

    try:
        from mcp_server.src.models.get_model import client

        response = client.models.generate_content(
            model=settings.MODEL_ID,
            contents=prompt,
            config=config,
        )
        return response.parsed
    except Exception as exc:
        if not settings.ORCHESTRATOR_ENABLE_OFFLINE_FALLBACK:
            raise

        logger.warning("Orchestrator LLM unavailable; using offline fallback task plan. reason={}", exc)
        return _build_offline_task_plan(query)
