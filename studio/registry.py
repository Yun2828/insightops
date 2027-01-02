"""Registry retained by the original combined prototype."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    display_name: str
    purpose: str
    adapter: str

    def to_dict(self):
        return asdict(self)


def default_registry():
    return [
        AgentSpec("refund-support", "Refund Support Agent", "Simulated refund benchmark", "local").to_dict(),
        AgentSpec("executive-intelligence", "Executive Intelligence Agent", "Synthetic accessibility briefing", "remote_http").to_dict(),
    ]
