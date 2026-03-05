from datetime import datetime

from pydantic import BaseModel, Field


class RunbookSummary(BaseModel):
    runbook_id: str
    title: str
    service: str | None = None
    tags: list[str] = Field(default_factory=list)
    relevance_score: float | None = None
    snippet: str | None = None


class RunbooksSearchResult(BaseModel):
    context_id: str
    query: str
    results: list[RunbookSummary]


class Runbook(BaseModel):
    runbook_id: str
    title: str
    service: str | None = None
    content: str
    last_updated: datetime | str | None = None
    authors: list[str] = Field(default_factory=list)