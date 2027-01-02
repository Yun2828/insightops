"""Persistent external-agent catalog used by the Evaluation Studio."""
import json
import os
import re
from pathlib import Path
from .contracts import AgentSpec


class AgentRegistry:
    def __init__(self, path=None):
        self._agents = {}
        self.path = Path(path or os.getenv("STUDIO_AGENT_REGISTRY", Path(__file__).resolve().parent.parent / "data" / "agents.json"))
        self._load()

    def _load(self):
        if not self.path.exists():
            return
        try:
            for item in json.loads(self.path.read_text()):
                self._agents[item["agent_id"]] = AgentSpec(**item)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"Invalid agent registry: {exc}") from exc

    def register(self, spec: AgentSpec):
        if spec.agent_id in self._agents:
            raise ValueError(f"Agent already registered: {spec.agent_id}")
        self._agents[spec.agent_id] = spec
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.list(), indent=2))

    def get(self, agent_id):
        try:
            return self._agents[agent_id]
        except KeyError as exc:
            raise KeyError(f"Unknown agent: {agent_id}") from exc

    def update(self, agent_id, payload):
        current = self.get(agent_id)
        merged = current.to_dict() | payload
        merged["agent_id"] = agent_id
        replacement = validate_registration(merged)
        self._agents[agent_id] = replacement
        self.path.write_text(json.dumps(self.list(), indent=2))
        return replacement

    def remove(self, agent_id):
        self.get(agent_id)
        del self._agents[agent_id]
        self.path.write_text(json.dumps(self.list(), indent=2))

    def list(self):
        return [spec.to_dict() for spec in self._agents.values()]


def validate_registration(payload):
    """Validate registration metadata without storing credentials."""
    name = str(payload.get("display_name", "")).strip()
    if not name or len(name) > 120:
        raise ValueError("display_name is required and must be under 120 characters")
    agent_id = str(payload.get("agent_id", re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")))
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", agent_id):
        raise ValueError("agent_id must contain 2-63 lowercase letters, numbers, or hyphens")
    method = payload.get("adapter", "http")
    if method not in {"http", "local_python"}:
        raise ValueError("adapter must be http or local_python")
    endpoint = str(payload.get("endpoint", "")).strip()
    if method == "http":
        if not (endpoint.startswith("https://") or endpoint.startswith("http://127.0.0.1") or endpoint.startswith("http://localhost")):
            raise ValueError("HTTP agents must use HTTPS or a local development endpoint")
    architectures = tuple(payload.get("supported_architectures") or ["v1_single_prompt"])
    if not architectures or any(not isinstance(x, str) for x in architectures):
        raise ValueError("supported_architectures must be a non-empty list")
    return AgentSpec(agent_id, name, str(payload.get("purpose", "")), architectures,
                     tuple(payload.get("benchmark_ids") or []), method, endpoint,
                     payload.get("input_mapping") or {}, payload.get("output_mapping") or {},
                     payload.get("auth_env_var"))


def default_registry():
    """Return the persisted registry; a fresh Studio intentionally starts empty."""
    return AgentRegistry()
