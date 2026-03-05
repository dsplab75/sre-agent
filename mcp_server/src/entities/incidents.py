from typing import Any

from pydantic import BaseModel, Field


class IncidentContext(BaseModel):
    """Returned by incident_start_context and incident_get_context."""
    context_id: str
    service: str
    env: str
    scenario: str
    start_time: str
    end_time: str
    raw: dict[str, Any] = Field(default_factory=dict)