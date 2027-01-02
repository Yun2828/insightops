"""Normalized result contract for the original combined application."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class AgentResultContract:
    agent_id: str
    runtime_id: str
    execution_mode: str
    status: str
    model: str
    estimated_cost_usd: float | None

    def to_dict(self):
        return asdict(self)
