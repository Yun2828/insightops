"""Black-box evaluation for external agents with optional telemetry."""
import time


def score_result(result, scenario):
    checks = []
    report = result.get("report")
    if report is None:
        output = result.get("final_output") or result.get("answer")
        checks.append({"name": "produced_output", "passed": bool(output), "detail": "Output is available" if output else "No output returned"})
    else:
        required = set(scenario.get("required_report_fields", []))
        checks.append({"name": "report_schema", "passed": required <= set(report), "detail": "Required fields present" if required <= set(report) else "Required fields missing"})
        evidence = [f for finding in report.get("findings", []) for f in finding.get("evidence_ids", [])]
        if scenario.get("requires_evidence", False):
            checks.append({"name": "evidence_present", "passed": bool(evidence), "detail": "Evidence identifiers returned" if evidence else "No evidence identifiers returned"})
    passed = all(check["passed"] for check in checks)
    return {"status": "pass" if passed else "fail", "checks": checks,
            "telemetry_available": bool(result.get("usage") or result.get("events") or result.get("tool_calls")),
            "cost": result.get("estimated_cost_usd"), "latency_seconds": result.get("latency_seconds")}
