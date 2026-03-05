from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class DeployStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    IN_PROGRESS = "in_progress"


class Deploy(BaseModel):
    deploy_id: str
    service: str
    version: str
    deployed_at: datetime | str
    deployed_by: str
    status: DeployStatus
    diff_url: str | None = None
    commit_sha: str | None = None
    commit_message: str | None = None


class DeploysResult(BaseModel):
    context_id: str
    deploys: list[Deploy]
