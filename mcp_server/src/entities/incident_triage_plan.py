from __future__ import annotations

from pydantic import BaseModel, Field

from mcp_server.src.entities.hypothesis import Hypothesis
from mcp_server.src.entities.severity import Severity
from mcp_server.src.entities.tasks import Task


class IncidentTriagePlan(BaseModel):
    incident_summary: str = Field(..., description="One-sentence summary of the incident")
    severity: Severity = Field(..., description="Incident severity level")
    affected_services: list[str] = Field(..., min_length=1, description="Services confirmed or suspected to be affected")
    hypotheses: list[Hypothesis] = Field(..., min_length=1, description="Ranked list of root cause hypotheses")
    task_plan: list[Task] = Field(..., min_length=1, description="Ordered, phased task plan for worker agents")
    escalation_triggers: list[str] = Field(..., description="Conditions that should cause the swarm to pause and re-orchestrate")
    time_box_minutes: int = Field(..., ge=1, description="Maximum minutes before the orchestrator must re-evaluate")
