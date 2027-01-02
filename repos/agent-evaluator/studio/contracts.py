"""Small, dependency-free contracts shared by local and remote adapters."""
from dataclasses import dataclass, asdict
from typing import Any


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    display_name: str
    purpose: str
    supported_architectures: tuple[str, ...]
    benchmark_ids: tuple[str, ...]
    adapter: str
    endpoint: str = ""
    input_mapping: dict | None = None
    output_mapping: dict | None = None
    auth_env_var: str | None = None

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class EvaluationScenario:
    scenario_id: str
    benchmark_id: str
    objective: str
    split: str
    rubric: tuple[str, ...]

    def to_dict(self):
        return asdict(self)


def normalize_result(result: dict[str, Any], agent_id: str, runtime_id: str) -> dict[str, Any]:
    """Add contract metadata without turning unavailable values into zeroes."""
    normalized = dict(result)
    normalized.setdefault("agent_id", agent_id)
    normalized.setdefault("runtime_id", runtime_id)
    normalized.setdefault("architecture", runtime_id)
    normalized.setdefault("model", "unavailable")
    normalized.setdefault("execution_mode", "unknown")
    normalized.setdefault("configuration_version", "unknown")
    normalized.setdefault("input", {})
    normalized.setdefault("events", [])
    normalized.setdefault("tool_calls", normalized.get("trace", []))
    normalized.setdefault("usage", {})
    normalized.setdefault("estimated_cost_usd", None)
    normalized.setdefault("latency_seconds", normalized.get("elapsed_seconds"))
    normalized.setdefault("error", None)
    normalized.setdefault("termination_reason", None)
    return normalized
