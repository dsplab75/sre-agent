from enum import Enum


class PriorProbability(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"