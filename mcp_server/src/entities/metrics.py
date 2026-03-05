from datetime import datetime

from pydantic import BaseModel, Field


class MetricPoint(BaseModel):
    timestamp: datetime | str
    value: float
    labels: dict[str, str] = Field(default_factory=dict)


class MetricsResult(BaseModel):
    context_id: str
    metric_name: str
    points: list[MetricPoint]
    unit: str | None = None