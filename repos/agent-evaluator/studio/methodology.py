"""Offline-first trace review, annotation, evaluator, and release-gate primitives."""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import random
import re
from pathlib import Path
import uuid


def utc_now():
    return datetime.now(timezone.utc).isoformat()


_SECRET_KEYS = {"api_key", "apikey", "authorization", "cookie", "password", "secret", "token"}
_SECRET_RE = re.compile(r"(?i)(bearer\s+|api[_-]?key\s*[=:]\s*)[^\s,;]+")


def redact(value):
    if isinstance(value, dict):
        return {key: "[REDACTED]" if key.lower() in _SECRET_KEYS else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return _SECRET_RE.sub(lambda match: match.group(1) + "[REDACTED]", value) if isinstance(value, str) else value


class JsonCollection:
    def __init__(self, path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True)

    def all(self):
        if not self.path.exists(): return []
        try:
            value = json.loads(self.path.read_text()); return value if isinstance(value, list) else []
        except (OSError, ValueError): return []

    def write(self, items): self.path.write_text(json.dumps(items, indent=2, ensure_ascii=False))


class SpendingLedger:
    """Persistent estimates and provider-reported amounts; never conflates them."""
    def __init__(self, path=None): self.collection = JsonCollection(path or Path(__file__).resolve().parent.parent / "spending" / "ledger.json")
    def record(self, run_id, estimated=None, provider_reported=None, runtime=None, model=None):
        item = {"run_id": run_id, "estimated_cost_usd": estimated, "provider_reported_cost_usd": provider_reported, "runtime": runtime, "model": model, "recorded_utc": utc_now()}
        values = [x for x in self.collection.all() if x.get("run_id") != run_id]; values.append(item); self.collection.write(values); return item
    def summary(self):
        values = self.collection.all()
        return {"runs": len(values), "estimated_total_usd": sum(x["estimated_cost_usd"] or 0 for x in values), "provider_reported_total_usd": sum(x["provider_reported_cost_usd"] or 0 for x in values), "provider_reported_available": any(x.get("provider_reported_cost_usd") is not None for x in values)}


class TraceStore:
    def __init__(self, path=None): self.collection = JsonCollection(path or Path(__file__).resolve().parent.parent / "traces" / "traces.json")

    def save(self, trace, trace_id=None):
        item = redact(dict(trace)); item["trace_id"] = trace_id or item.get("trace_id") or uuid.uuid4().hex
        item.setdefault("created_utc", utc_now()); item.setdefault("telemetry", {"available": bool(item.get("events") or item.get("tool_calls") or item.get("usage"))})
        items = [old for old in self.collection.all() if old.get("trace_id") != item["trace_id"]]; items.append(item); self.collection.write(items); return item

    def get(self, trace_id): return next((item for item in self.collection.all() if item.get("trace_id") == trace_id), None)

    def search(self, filters=None):
        results = self.collection.all()
        for key, expected in (filters or {}).items():
            if expected not in (None, ""): results = [item for item in results if str(item.get(key)) == str(expected)]
        return results

    def sample(self, strategy="random", limit=10, seed=0, filters=None):
        items = self.search(filters); limit = max(0, int(limit))
        if strategy == "random": return random.Random(seed).sample(items, min(limit, len(items)))
        if strategy == "failure": return [x for x in items if x.get("status") in {"failed", "error", "incomplete"}][:limit]
        if strategy == "high_cost": return sorted(items, key=lambda x: x.get("estimated_cost_usd") or -1, reverse=True)[:limit]
        if strategy == "high_latency": return sorted(items, key=lambda x: x.get("latency_seconds") or -1, reverse=True)[:limit]
        if strategy == "tool_outlier": return sorted(items, key=lambda x: len(x.get("tool_calls", x.get("trace", []))), reverse=True)[:limit]
        raise ValueError("strategy must be random, failure, high_cost, high_latency, or tool_outlier")


class AnnotationStore:
    def __init__(self, path=None): self.collection = JsonCollection(path or Path(__file__).resolve().parent.parent / "traces" / "annotations.json")

    def save(self, trace_id, label, categories=None, notes="", reviewer_id=None, event_ids=None, annotation_id=None):
        if label not in {"pass", "fail", "uncertain"}: raise ValueError("label must be pass, fail, or uncertain")
        old = next((x for x in self.collection.all() if x.get("annotation_id") == annotation_id), None)
        item = {"annotation_id": annotation_id or uuid.uuid4().hex, "trace_id": trace_id, "label": label, "categories": list(categories or []), "notes": notes, "reviewer_id": reviewer_id, "event_ids": list(event_ids or []), "version": (old.get("version", 1) + 1 if old else 1), "updated_utc": utc_now()}
        items = [x for x in self.collection.all() if x.get("annotation_id") != item["annotation_id"]]; items.append(item); self.collection.write(items); return item

    def for_trace(self, trace_id): return [x for x in self.collection.all() if x.get("trace_id") == trace_id]


@dataclass
class FailureCategory:
    category_id: str
    name: str
    description: str
    severity: str = "medium"
    version: int = 1


class FailureTaxonomy:
    def __init__(self, path=None): self.collection = JsonCollection(path or Path(__file__).resolve().parent.parent / "traces" / "failure_categories.json")
    def list(self): return self.collection.all()
    def create(self, name, description, severity="medium"):
        if severity not in {"low", "medium", "high", "critical"}: raise ValueError("invalid severity")
        item = asdict(FailureCategory(uuid.uuid4().hex[:12], name, description, severity)); values = self.collection.all(); values.append(item); self.collection.write(values); return item
    def frequencies(self, annotations):
        counts = {}
        for annotation in annotations:
            for category in annotation.get("categories", []): counts[category] = counts.get(category, 0) + 1
        return counts


@dataclass
class EvaluatorSpec:
    evaluator_id: str
    name: str
    target_failure_mode: str
    kind: str
    instructions: str = ""
    expected_behavior: str = ""
    version: int = 1
    examples: list = field(default_factory=list)


class EvaluatorCatalog:
    def __init__(self, path=None): self.collection = JsonCollection(path or Path(__file__).resolve().parent.parent / "evaluators" / "evaluators.json")
    def save(self, spec):
        item = asdict(spec); values = [x for x in self.collection.all() if x.get("evaluator_id") != spec.evaluator_id]; values.append(item); self.collection.write(values); return item
    def list(self): return self.collection.all()


def evaluate_deterministic(spec, trace, scenario=None):
    scenario = scenario or {}; kind = spec.kind if isinstance(spec, EvaluatorSpec) else spec.get("kind"); checks = []
    if kind == "required_fields":
        report = trace.get("report") or {}; required = set(scenario.get("required_fields", [])); checks.append({"name": "required_fields", "passed": required <= set(report), "expected": sorted(required)})
    elif kind == "forbidden_tool":
        forbidden = scenario.get("tool", ""); tools = [x.get("tool", x.get("name")) for x in trace.get("tool_calls", trace.get("trace", []))]; checks.append({"name": "forbidden_tool", "passed": forbidden not in tools, "tool": forbidden})
    elif kind == "status_completed": checks.append({"name": "status_completed", "passed": trace.get("status") == "completed"})
    else: raise ValueError("Unsupported deterministic evaluator kind")
    passed = all(x["passed"] for x in checks)
    return {"status": "pass" if passed else "fail", "checks": checks, "failure_positive": not passed, "evaluator_version": spec.version if isinstance(spec, EvaluatorSpec) else spec.get("version", 1)}


def validate_evaluator(records, evaluator, partition="held_out"):
    tp = tn = fp = fn = 0; disagreements = []
    for record in [x for x in records if x.get("partition") == partition]:
        predicted = evaluate_deterministic(evaluator, record.get("trace", record), record.get("scenario")).get("failure_positive", False); actual = record.get("human_failure")
        if actual is None: continue
        if predicted and actual: tp += 1
        elif not predicted and not actual: tn += 1
        elif predicted: fp += 1
        else: fn += 1
        if predicted != actual: disagreements.append(record.get("trace_id"))
    precision = tp / (tp + fp) if tp + fp else None; recall = tp / (tp + fn) if tp + fn else None; f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    return {"partition": partition, "labeled_records": tp + tn + fp + fn, "confusion_matrix": {"true_positive": tp, "true_negative": tn, "false_positive": fp, "false_negative": fn}, "precision": precision, "recall": recall, "f1": f1, "disagreements": disagreements}


def evaluate_quality_gate(metrics, requirements):
    results = []
    for requirement in requirements:
        metric = requirement["metric"]; actual = metrics.get(metric); operator = requirement.get("operator", ">="); threshold = requirement["threshold"]
        if actual is None: passed = False; detail = "metric unavailable"
        elif operator == ">=": passed = actual >= threshold; detail = f"{actual} >= {threshold}"
        elif operator == "<=": passed = actual <= threshold; detail = f"{actual} <= {threshold}"
        elif operator == "==": passed = actual == threshold; detail = f"{actual} == {threshold}"
        else: raise ValueError("operator must be >=, <=, or ==")
        results.append({"metric": metric, "passed": passed, "blocking": bool(requirement.get("blocking", True)), "detail": detail})
    return {"passed": all(x["passed"] for x in results if x["blocking"]), "requirements": results}
