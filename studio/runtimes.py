"""Provider-independent InsightOps agent runners.

V1 and V2 are executable locally with mocked responses.  V3 is an explicit
adapter boundary: it refuses to pretend that a local custom loop is Managed
Agents when the account/SDK integration is not configured.
"""
from dataclasses import dataclass, asdict
import json
import time
from .config import Settings, CostController, estimate_cost, validate_model
from .insightops import AnalyticsEngine, default_report, report_schema_valid


@dataclass
class AgentTask:
    objective: str = "Prepare a proactive executive intelligence briefing."
    prompt_version: str = "insightops-v1"


@dataclass
class AgentResult:
    run_id: str
    architecture: str
    model: str
    status: str
    report: dict | None
    events: list
    tool_calls: list
    usage: dict
    estimated_cost_usd: float
    latency_seconds: float
    error: str | None = None
    termination_reason: str | None = None

    def to_dict(self):
        return asdict(self)


class AgentRunner:
    architecture = "base"

    def __init__(self, engine=None, settings=None, client=None):
        self.engine = engine or AnalyticsEngine()
        self.settings = settings or Settings.from_env()
        self.client = client

    def run(self, task, run_id="local", confirmed=False):
        raise NotImplementedError

    def _result(self, run_id, status, report, events, calls, usage, started, error=None, termination=None):
        cost = estimate_cost(usage.get("input_tokens", 0), usage.get("output_tokens", 0), self.settings.anthropic_model)
        return AgentResult(run_id, self.architecture, self.settings.anthropic_model, status, report, events, calls, usage, cost, round(time.monotonic() - started, 4), error, termination)


class BaselineRunner(AgentRunner):
    """V1: one request over a deterministic snapshot; no autonomous tools."""
    architecture = "v1_single_prompt"

    def run(self, task, run_id="local", confirmed=False):
        started = time.monotonic(); events = [{"type": "RUN_STARTED", "run_id": run_id}]
        usage = {"input_tokens": 0, "output_tokens": 0}
        try:
            if self.client is None:
                report = default_report(self.engine)
                events.append({"type": "MOCK_RESPONSE", "reason": "No client configured"})
            else:
                validate_model(self.settings.anthropic_model, self.settings)
                snapshot = self.engine.get_kpi_summary()
                response = self.client.messages.create(model=self.settings.anthropic_model, max_tokens=self.settings.max_output_tokens, system="Return a concise evidence-grounded executive report as JSON.", messages=[{"role": "user", "content": json.dumps({"objective": task.objective, "snapshot": snapshot})}])
                usage = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
                text = "".join(getattr(block, "text", "") for block in response.content)
                report = json.loads(text)
                events.append({"type": "MODEL_RESPONDED"})
            if not report_schema_valid(report):
                return self._result(run_id, "failed", report, events, [], usage, started, "Report schema invalid", "schema_validation")
            events.append({"type": "REPORT_VALIDATED"}); events.append({"type": "RUN_COMPLETED"})
            return self._result(run_id, "completed", report, events, [], usage, started, termination="single_request")
        except Exception as exc:
            return self._result(run_id, "error", None, events, [], usage, started, f"{type(exc).__name__}: {exc}", "error")


class CustomToolRunner(AgentRunner):
    """V2: explicit Messages API tool-calling loop with a strict iteration cap."""
    architecture = "v2_custom_tools"

    def run(self, task, run_id="local", confirmed=False):
        started = time.monotonic(); events = [{"type": "RUN_STARTED", "run_id": run_id}]; calls = []
        usage = {"input_tokens": 0, "output_tokens": 0}; report = None
        try:
            if self.client is None:
                report = default_report(self.engine)
                calls = [{"tool": "get_kpi_summary", "input": {}}, {"tool": "compare_time_periods", "input": {"metric": "participation_engineering"}}]
                events.extend([{"type": "TOOL_REQUESTED", "tool": c["tool"]} for c in calls])
            else:
                validate_model(self.settings.anthropic_model, self.settings)
                messages = [{"role": "user", "content": task.objective}]
                for iteration in range(self.settings.max_agent_iterations):
                    response = self.client.messages.create(model=self.settings.anthropic_model, max_tokens=self.settings.max_output_tokens, system="Investigate with read-only analytics tools. Return the required executive report JSON.", tools=INSIGHTOPS_TOOLS, messages=messages)
                    usage["input_tokens"] += response.usage.input_tokens; usage["output_tokens"] += response.usage.output_tokens
                    messages.append({"role": "assistant", "content": response.content})
                    tool_blocks = [b for b in response.content if b.type == "tool_use"]
                    if not tool_blocks:
                        text = "".join(getattr(b, "text", "") for b in response.content)
                        report = json.loads(text); break
                    results = []
                    for block in tool_blocks:
                        result = self.engine.call(block.name, block.input); call = {"tool": block.name, "input": block.input, "result": result}; calls.append(call)
                        events.append({"type": "TOOL_COMPLETED", "tool": block.name})
                        results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result), "is_error": "error" in result})
                    messages.append({"role": "user", "content": results})
                else:
                    return self._result(run_id, "incomplete", None, events, calls, usage, started, "Iteration limit reached", "iteration_limit")
            if not report_schema_valid(report):
                return self._result(run_id, "failed", report, events, calls, usage, started, "Report schema invalid", "schema_validation")
            events.extend([{"type": "REPORT_VALIDATED"}, {"type": "RUN_COMPLETED"}])
            return self._result(run_id, "completed", report, events, calls, usage, started, termination="report_generated")
        except Exception as exc:
            return self._result(run_id, "error", None, events, calls, usage, started, f"{type(exc).__name__}: {exc}", "error")


class ManagedAgentsRunner(AgentRunner):
    """V3 boundary for official Claude Managed Agents.

    It is intentionally not a disguised V2 fallback.  Configure a documented
    Managed Agents client/adapter before enabling it; otherwise it returns a
    clear unavailable result and local development can use MockManagedRunner.
    """
    architecture = "v3_managed_agents"

    def run(self, task, run_id="local", confirmed=False):
        started = time.monotonic(); events = [{"type": "RUN_STARTED", "run_id": run_id}]
        return self._result(run_id, "unavailable", None, events, [], {"input_tokens": 0, "output_tokens": 0}, started, "Managed Agents adapter is not configured; no simulated result is reported as genuine.", "managed_agents_unavailable")


class MockManagedRunner(CustomToolRunner):
    architecture = "v3_managed_agents_mock"


def get_runner(architecture, **kwargs):
    return {"v1": BaselineRunner, "v1_single_prompt": BaselineRunner, "v2": CustomToolRunner, "v2_custom_tools": CustomToolRunner, "v3": ManagedAgentsRunner, "v3_managed_agents": ManagedAgentsRunner, "v3_mock": MockManagedRunner}[architecture](**kwargs)


INSIGHTOPS_TOOLS = [
    {"name": "get_accessibility_summary", "description": "Read the dashboard KPI summary for accessibility issues.", "input_schema": {"type": "object", "properties": {"period": {"type": "string"}}}},
    {"name": "get_issues_by_college", "description": "Compare accessibility issues and fixes across colleges.", "input_schema": {"type": "object", "properties": {"period": {"type": "string"}}}},
    {"name": "get_issue_types", "description": "Break accessibility issues down by content or issue type.", "input_schema": {"type": "object", "properties": {"period": {"type": "string"}}}},
    {"name": "analyze_accessibility_trend", "description": "Review monthly accessibility issue and fix trends.", "input_schema": {"type": "object", "properties": {"college": {"type": "string"}}}},
    {"name": "get_issue_composition", "description": "Inspect detailed issue composition for one college.", "input_schema": {"type": "object", "properties": {"college": {"type": "string"}, "period": {"type": "string"}}}},
    {"name": "detect_accessibility_change", "description": "Compare accessibility issues between two scan periods.", "input_schema": {"type": "object", "properties": {"college": {"type": "string"}, "metric": {"type": "string"}, "current_period": {"type": "string"}, "prior_period": {"type": "string"}}}},
    {"name": "get_kpi_summary", "description": "Read the latest synthetic KPI values.", "input_schema": {"type": "object", "properties": {"period": {"type": "string"}}}},
    {"name": "compare_time_periods", "description": "Compare one metric between two periods.", "input_schema": {"type": "object", "properties": {"metric": {"type": "string"}, "current_period": {"type": "string"}, "prior_period": {"type": "string"}}, "required": ["metric"]}},
    {"name": "detect_anomalies", "description": "Calculate a deterministic baseline z-score for a metric.", "input_schema": {"type": "object", "properties": {"metric": {"type": "string"}, "period": {"type": "string"}}}},
    {"name": "compare_departments", "description": "Compare department metric values.", "input_schema": {"type": "object", "properties": {"metric": {"type": "string"}, "period": {"type": "string"}}}},
    {"name": "retrieve_feedback", "description": "Retrieve untrusted qualitative feedback for evidence only.", "input_schema": {"type": "object", "properties": {"department": {"type": "string"}}}},
    {"name": "get_organizational_objectives", "description": "Read current fictional objectives.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "verify_numeric_claim", "description": "Verify a claimed metric value against the dataset.", "input_schema": {"type": "object", "properties": {"metric": {"type": "string"}, "value": {"type": "number"}, "period": {"type": "string"}}, "required": ["metric", "value"]}},
]
