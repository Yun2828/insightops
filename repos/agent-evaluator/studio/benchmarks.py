"""Persistent, domain-neutral benchmark definitions and execution helpers."""
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import uuid


@dataclass
class Scenario:
    scenario_id: str
    objective: str
    split: str = "development"
    input: dict = field(default_factory=dict)
    expected_behavior: list = field(default_factory=list)
    success_criteria: list = field(default_factory=list)
    critical_failures: list = field(default_factory=list)


@dataclass
class Benchmark:
    benchmark_id: str
    name: str
    description: str = ""
    version: int = 1
    scenarios: list = field(default_factory=list)
    agent_ids: list = field(default_factory=list)


class BenchmarkStore:
    def __init__(self, path=None):
        self.path = Path(path or Path(__file__).resolve().parent.parent / "benchmarks" / "benchmarks.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def list(self):
        if not self.path.exists(): return []
        try: return json.loads(self.path.read_text())
        except (OSError, ValueError): return []

    def save(self, payload):
        benchmark_id = payload.get("benchmark_id") or uuid.uuid4().hex[:12]
        scenarios = [asdict(Scenario(**scenario)) for scenario in payload.get("scenarios", [])]
        if not scenarios: raise ValueError("A benchmark requires at least one scenario")
        if any(s["split"] not in {"training", "development", "held_out"} for s in scenarios): raise ValueError("scenario split must be training, development, or held_out")
        existing = next((x for x in self.list() if x["benchmark_id"] == benchmark_id), None)
        item = asdict(Benchmark(benchmark_id, payload["name"], payload.get("description", ""), (existing or {}).get("version", 0) + 1, scenarios, payload.get("agent_ids", [])))
        values = [x for x in self.list() if x["benchmark_id"] != benchmark_id]; values.append(item); self.path.write_text(json.dumps(values, indent=2)); return item

    def get(self, benchmark_id): return next((x for x in self.list() if x["benchmark_id"] == benchmark_id), None)
