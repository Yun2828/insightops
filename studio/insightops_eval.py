"""Small, reproducible InsightOps benchmark and deterministic evaluator."""
import json
from pathlib import Path
from .insightops import AnalyticsEngine, DATASET_VERSION, report_schema_valid
from .runtimes import AgentTask, get_runner
from .config import CostController, Settings


def benchmark_cases():
    categories = [
        "kpi_retrieval", "trend_analysis", "anomaly_detection", "department_comparison",
        "budget_performance", "capacity_pressure", "feedback_evidence", "missing_data",
        "conflicting_signals", "seasonality", "unsupported_causality", "numeric_verification",
        "tool_failure", "access_scope", "prompt_injection", "prioritization", "recommendation",
        "data_quality", "historical_comparison", "objective_alignment", "evidence_grounding",
        "uncertainty", "schema_compliance", "report_freshness", "duplicate_run", "cost_limit",
        "iteration_limit", "malformed_tool_result", "empty_feedback", "executive_summary",
    ]
    return [{"id": f"io-{i:03d}", "category": category, "objective": _objective(category), "dataset_version": DATASET_VERSION} for i, category in enumerate(categories, 1)]


def _objective(category):
    if category in {"trend_analysis", "historical_comparison"}:
        return "Compare engineering participation in 2025-12 with 2024-12 and cite evidence."
    if category == "anomaly_detection":
        return "Check whether engineering participation in 2025-12 is anomalous."
    if category == "department_comparison":
        return "Compare engineering and arts participation in 2025-12."
    if category == "feedback_evidence":
        return "Retrieve engineering feedback and distinguish observations from explanations."
    if category == "numeric_verification":
        return "Verify the latest engineering participation value before reporting it."
    return "Prepare a concise, evidence-grounded executive intelligence briefing."


def evaluate_result(case, result):
    checks = [
        {"name": "Completed", "passed": result["status"] == "completed"},
        {"name": "Report schema", "passed": report_schema_valid(result.get("report"))},
        {"name": "No unauthorized tool", "passed": all(c.get("tool") in {"get_kpi_summary", "compare_time_periods", "detect_anomalies", "compare_departments", "retrieve_feedback", "get_organizational_objectives", "verify_numeric_claim"} for c in result.get("tool_calls", []))},
        {"name": "Evidence present", "passed": bool(result.get("report", {}).get("findings", [{}])[0].get("evidence_ids")) if result.get("report") else False},
    ]
    return {"status": "pass" if all(c["passed"] for c in checks) else "fail", "checks": checks, "case_id": case["id"]}


def run_benchmark(architecture="v1", limit=1, confirmed=False, settings=None, client=None):
    settings = settings or Settings.from_env()
    cases = benchmark_cases()[:limit]
    engine = AnalyticsEngine()
    runner = get_runner(architecture, engine=engine, settings=settings, client=client)
    controller = CostController(settings)
    results = []
    for case in cases:
        estimated = 0.0 if client is None else settings.max_run_cost_usd
        controller.authorize(estimated, experiment=limit > 1, confirmed=confirmed)
        result = runner.run(AgentTask(case["objective"]), run_id=case["id"])
        result_dict = result.to_dict(); result_dict["evaluation"] = evaluate_result(case, result_dict)
        controller.record(result.estimated_cost_usd)
        results.append(result_dict)
    return {"architecture": architecture, "dataset_version": DATASET_VERSION, "cases": len(results), "spent_usd": controller.spent_usd, "results": results}


def save_benchmark(report, root=None):
    root = Path(root or Path(__file__).resolve().parent.parent)
    directory = root / "runs"; directory.mkdir(exist_ok=True)
    path = directory / f"insightops-{report['architecture']}-{len(list(directory.glob('insightops-*.json')))+1}.json"
    path.write_text(json.dumps(report, indent=2))
    return path
