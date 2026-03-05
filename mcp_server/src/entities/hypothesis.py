from pydantic import BaseModel, Field

from mcp_server.src.entities.prior_probability import PriorProbability


class Hypothesis(BaseModel):
    id: str = Field(..., description="Unique hypothesis identifier, e.g. H1, H2")
    description: str = Field(..., description="Brief hypothesis statement")
    prior_probability: PriorProbability = Field(..., description="Estimated likelihood before gathering evidence")
