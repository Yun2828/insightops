"""Deterministic synthetic executive analytics and report validation.

The analytics layer is deliberately independent of any LLM.  It is the source
of numeric truth for both the executive application and its evaluations.
"""
from dataclasses import dataclass, asdict
from datetime import date
import json
from pathlib import Path
import statistics
from .accessibility import AccessibilityEngine


DATASET_VERSION = "insightops-synthetic-v1"


def _months():
    return [f"2024-{m:02d}" for m in range(1, 13)] + [f"2025-{m:02d}" for m in range(1, 13)]


def load_dataset():
    """Return reproducible fictional university metrics; no external data is used."""
    months = _months()
    rows = []
    for i, month in enumerate(months):
        seasonal = 1.0 + (0.08 if int(month[-2:]) in (9, 10) else -0.04 if int(month[-2:]) in (6, 7) else 0)
        rows.append({
            "period": month,
            "engagement": round(1000 * seasonal - max(0, i - 14) * 12, 2),
            "participation_engineering": round(240 * seasonal - max(0, i - 12) * 8, 2),
            "participation_arts": round(180 * seasonal + i * 1.2, 2),
            "budget_utilization": round(0.60 + i * 0.012, 4),
            "satisfaction": round(0.78 - max(0, i - 16) * 0.008, 4),
            "capacity_demand": round(0.82 + max(0, i - 15) * 0.012, 4),
        })
    return {"version": DATASET_VERSION, "rows": rows, "feedback": [
        {"id": "fb-001", "period": "2025-10", "department": "engineering", "text": "Advising appointments are difficult to find."},
        {"id": "fb-002", "period": "2025-11", "department": "engineering", "text": "More students are waiting for support."},
        {"id": "fb-003", "period": "2025-11", "department": "arts", "text": "The program community feels strong."},
    ], "objectives": ["Improve participation access", "Keep support capacity aligned with demand"]}


@dataclass
class ToolResult:
    tool: str
    data: dict
    evidence_ids: list


class AnalyticsEngine:
    """Read-only, allowlisted analytics tools with structured results."""
    def __init__(self, dataset=None):
        self.dataset = dataset or load_dataset()
        self.rows = self.dataset["rows"]
        self.accessibility = AccessibilityEngine()
        self.allowed_tools = {
            "get_kpi_summary": self.get_kpi_summary,
            "compare_time_periods": self.compare_time_periods,
            "detect_anomalies": self.detect_anomalies,
            "compare_departments": self.compare_departments,
            "retrieve_feedback": self.retrieve_feedback,
            "get_organizational_objectives": self.get_organizational_objectives,
            "verify_numeric_claim": self.verify_numeric_claim,
        }

    def call(self, name, args):
        if name.startswith("get_accessibility_") or name.startswith("get_issue_") or name.startswith("analyze_accessibility_") or name.startswith("detect_accessibility_"):
            return self.accessibility.call(name, args)
        if name not in self.allowed_tools:
            return {"error": "unknown or unauthorized tool", "tool": name}
        if not isinstance(args, dict):
            return {"error": "arguments must be an object"}
        try:
            return self.allowed_tools[name](**args)
        except (TypeError, ValueError) as exc:
            return {"error": str(exc)}

    def get_kpi_summary(self, period=None):
        row = self.rows[-1] if period is None else next((r for r in self.rows if r["period"] == period), None)
        if row is None:
            raise ValueError("unknown period")
        return {"period": row["period"], "metrics": {k: v for k, v in row.items() if k != "period"}, "evidence_ids": [f"kpi:{row['period']}"]}

    def compare_time_periods(self, metric, current_period="2025-12", prior_period="2024-12"):
        if metric not in self.rows[0]:
            raise ValueError("unknown metric")
        current = next(r[metric] for r in self.rows if r["period"] == current_period)
        prior = next(r[metric] for r in self.rows if r["period"] == prior_period)
        change = current - prior
        pct = None if prior == 0 else change / prior
        return {"metric": metric, "current_period": current_period, "prior_period": prior_period, "current": current, "prior": prior, "absolute_change": round(change, 4), "percent_change": round(pct, 4) if pct is not None else None, "evidence_ids": [f"compare:{metric}:{prior_period}:{current_period}"]}

    def detect_anomalies(self, metric="participation_engineering", period="2025-12"):
        values = [r[metric] for r in self.rows[:-1]]
        current = next(r[metric] for r in self.rows if r["period"] == period)
        mean = statistics.mean(values)
        stdev = statistics.pstdev(values) or 1
        z = (current - mean) / stdev
        return {"metric": metric, "period": period, "value": current, "baseline_mean": round(mean, 4), "robust_z_score": round(z, 4), "is_anomaly": abs(z) >= 2, "evidence_ids": [f"anomaly:{metric}:{period}"]}

    def compare_departments(self, metric="participation", period="2025-12"):
        suffix = "_" + metric if metric in ("engineering", "arts") else None
        if suffix:
            raise ValueError("use department-specific metric names for this dataset")
        result = {d: next(r[f"{metric}_{d}"] for r in self.rows if r["period"] == period) for d in ("engineering", "arts")}
        return {"period": period, "metric": metric, "values": result, "evidence_ids": [f"departments:{metric}:{period}"]}

    def retrieve_feedback(self, department=None):
        feedback = self.dataset["feedback"] if department is None else [f for f in self.dataset["feedback"] if f["department"] == department]
        return {"feedback": feedback, "evidence_ids": [f["id"] for f in feedback]}

    def get_organizational_objectives(self):
        return {"objectives": self.dataset["objectives"], "evidence_ids": ["objectives:current"]}

    def verify_numeric_claim(self, metric, value, period="2025-12", tolerance=0.01):
        actual = self.get_kpi_summary(period)["metrics"].get(metric)
        if actual is None:
            raise ValueError("unknown metric")
        return {"metric": metric, "claimed": value, "actual": actual, "within_tolerance": abs(float(value) - actual) <= tolerance, "evidence_ids": [f"kpi:{period}"]}


def report_schema_valid(report):
    required = {"executive_summary", "reporting_period", "overall_status", "findings", "recommended_actions", "limitations"}
    return isinstance(report, dict) and required <= set(report) and isinstance(report["findings"], list)


def default_report(engine):
    summary = engine.accessibility.get_dashboard_summary()
    comparison = engine.accessibility.detect_change("CSM")
    risks = engine.accessibility.high_risk(limit=3)
    return {
        "executive_summary": "Accessibility issues remain concentrated across several colleges; CSM shows a month-over-month change that warrants review.",
        "reporting_period": summary["period"], "overall_status": "attention",
        "important_changes": [comparison],
        "anomalies": [],
        "risk_priorities": risks["risks"],
        "findings": [{"id": "F-001", "title": "Accessibility issue trend requires review", "severity": "high", "observed_facts": [summary, comparison], "evidence_ids": summary["evidence_ids"] + comparison["evidence_ids"], "potential_explanation": "The dashboard pattern may reflect scan volume or content changes; cause is not established.", "uncertainty": "Synthetic data does not establish why issue counts changed.", "recommended_action": "Review CSM issue composition and prioritize high-volume categories."}],
        "recommended_actions": [{"action": "Review CSM accessibility issue composition", "priority": "high", "reason": "CSM is a high-volume area in the latest synthetic scan.", "responsible_role": "Digital accessibility leadership", "timeframe": "30 days", "expected_outcome": "Confirm the highest-volume issue categories and assign remediation owners.", "supporting_evidence": comparison["evidence_ids"], "metrics_to_monitor": ["total_accessibility_issues", "fixed_issues", "content_with_issues"]}],
        "limitations": ["Synthetic data only", "Issue counts are mock aggregates", "Correlation is not evidence of causation"],
    }
