# ---------------------------------------------------------------------------
# Worker result
# ---------------------------------------------------------------------------
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class WorkerStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"


class WorkerResult(BaseModel):
    task_id: str
    tool: str
    status: WorkerStatus
    raw: Any = Field(default=None, description="Raw tool response")
    finding: str | None = Field(default=None, description="One-sentence human-readable finding")
    error: str | None = Field(default=None)
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
