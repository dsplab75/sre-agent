from pydantic import BaseModel


class PatchResult(BaseModel):
    filename: str
    diff: str
    additions: int
    deletions: int