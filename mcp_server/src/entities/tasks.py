from pydantic import BaseModel, Field


class TaskParameter(BaseModel):
    name: str = Field(..., description="Tool parameter name")
    value: str = Field(..., description="Tool parameter value as a concrete string")


class Task(BaseModel):
    task_id: str = Field(..., description="Unique task identifier, e.g. T1, T2")
    phase: int = Field(..., ge=1, description="Execution phase — tasks in the same phase run in parallel")
    description: str = Field(..., description="What this task investigates")
    tool: str = Field(..., description="Name of the SRE tool the worker should invoke")
    parameters: list[TaskParameter] = Field(
        ..., min_length=1, description="Fully-specified tool parameters — no ambiguity for workers"
    )
    hypothesis_ids: list[str] = Field(default_factory=list, description="Hypotheses this task helps confirm or rule out")
    depends_on: list[str] = Field(default_factory=list, description="task_ids that must complete before this task runs")
    expected_output: str = Field(..., description="What a positive finding would look like")
