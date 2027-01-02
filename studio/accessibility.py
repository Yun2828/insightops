"""Synthetic accessibility analytics modeled on the supplied dashboard image.

The values are intentionally fictional. The generator creates monthly college
summaries, issue-type composition, and enough history for agent investigations.
"""
from statistics import mean, pstdev


COLLEGES = {
    "CENG": {"name": "College of Engineering", "base": 81020, "content": 108000},
    "OCOB": {"name": "Orfalea College of Business", "base": 69965, "content": 98000},
    "CSM": {"name": "College of Science and Mathematics", "base": 84387, "content": 112000},
    "CAED": {"name": "College of Architecture and Environmental Design", "base": 63681, "content": 92000},
    "CLA": {"name": "College of Liberal Arts", "base": 76659, "content": 139722},
}

ISSUE_TYPES = ["Excel", "PowerPoint", "Word", "Table", "Image", "PDF", "Color contrast", "Link", "Page heading", "Page structure"]


def _months():
    return [f"2025-{month:02d}" for month in range(1, 13)]


def generate_accessibility_dataset():
    rows = []
    for month_index, month in enumerate(_months()):
        seasonal = 1.08 if month[-2:] in {"09", "10"} else 0.94 if month[-2:] in {"06", "07"} else 1.0
        for college_index, (college, config) in enumerate(COLLEGES.items()):
            # CSM improves over the year; CENG and CLA grow slightly; others vary.
            trend = 1 + (month_index - 5) * (0.004 if college in {"CENG", "CLA"} else -0.006 if college == "CSM" else 0.001)
            total = round(config["base"] * seasonal * trend / 12)
            content = round(config["content"] * (1 + month_index * 0.002))
            fixed = round(total * (0.025 + month_index * 0.002))
            issue_counts = {
                "Excel": round(total * (0.015 + college_index * 0.001)),
                "PowerPoint": round(total * (0.055 + (month_index % 3) * 0.002)),
                "Word": round(total * (0.085 + college_index * 0.003)),
                "Table": round(total * 0.045),
                "Image": round(total * (0.16 + (0.02 if college == "CSM" else 0))),
                "PDF": round(total * (0.22 + (0.02 if college == "CENG" else 0))),
                "Color contrast": round(total * 0.055),
                "Link": round(total * 0.052),
                "Page heading": round(total * 0.045),
                "Page structure": round(total * 0.018),
            }
            rows.append({"scan_date": month, "college_code": college, "college_name": config["name"], "total_content_items": content, "total_accessibility_issues": total, "fixed_issues": fixed, "content_with_issues": round(content * min(0.62, 0.25 + total / max(content, 1))), "issue_counts": issue_counts})
    return {"version": "accessibility-synthetic-v1", "grain": "college-month", "rows": rows, "issue_types": ISSUE_TYPES, "synthetic": True}


class AccessibilityEngine:
    def __init__(self, dataset=None):
        self.dataset = dataset or generate_accessibility_dataset()
        self.rows = self.dataset["rows"]

    def _rows(self, college=None, period=None):
        return [r for r in self.rows if (college is None or r["college_code"] == college) and (period is None or r["scan_date"] == period)]

    def get_dashboard_summary(self, period="2025-12"):
        rows = self._rows(period=period)
        return {"period": period, "total_accessibility_issues": sum(r["total_accessibility_issues"] for r in rows), "fixed_issues": sum(r["fixed_issues"] for r in rows), "content_with_issues": sum(r["content_with_issues"] for r in rows), "total_content_items": sum(r["total_content_items"] for r in rows), "evidence_ids": [f"accessibility:summary:{period}"]}

    def issues_by_college(self, period="2025-12"):
        values = [{"college_code": r["college_code"], "college_name": r["college_name"], "issues": r["total_accessibility_issues"], "fixed": r["fixed_issues"], "evidence_id": f"accessibility:{r['college_code']}:{period}"} for r in self._rows(period=period)]
        return {"period": period, "colleges": values, "evidence_ids": [v["evidence_id"] for v in values]}

    def issue_types_across_colleges(self, period="2025-12"):
        totals = {issue_type: 0 for issue_type in ISSUE_TYPES}
        for row in self._rows(period=period):
            for issue_type, count in row["issue_counts"].items(): totals[issue_type] += count
        return {"period": period, "issue_counts": totals, "evidence_ids": [f"accessibility:types:{period}"]}

    def trend(self, college=None):
        points = []
        for period in _months():
            rows = self._rows(college=college, period=period)
            points.append({"period": period, "issues": sum(r["total_accessibility_issues"] for r in rows), "fixed": sum(r["fixed_issues"] for r in rows)})
        return {"college": college or "all", "points": points, "evidence_ids": [f"accessibility:trend:{college or 'all'}"]}

    def detailed_composition(self, college="CSM", period="2025-12"):
        rows = self._rows(college=college, period=period)
        if not rows: raise ValueError("unknown college or period")
        return {"college": college, "period": period, "issue_counts": rows[0]["issue_counts"], "evidence_ids": [f"accessibility:composition:{college}:{period}"]}

    def detect_change(self, college="CSM", metric="total_accessibility_issues", current_period="2025-12", prior_period="2025-11"):
        current_rows = self._rows(college=college, period=current_period); prior_rows = self._rows(college=college, period=prior_period)
        if not current_rows or not prior_rows: raise ValueError("unknown college or period")
        current = current_rows[0][metric]; prior = prior_rows[0][metric]
        return {"college": college, "metric": metric, "current_period": current_period, "prior_period": prior_period, "current": current, "prior": prior, "absolute_change": current - prior, "percent_change": round((current - prior) / prior, 4) if prior else None, "evidence_ids": [f"accessibility:change:{college}:{prior_period}:{current_period}"]}

    def call(self, name, args):
        tools = {"get_accessibility_summary": self.get_dashboard_summary, "get_issues_by_college": self.issues_by_college, "get_issue_types": self.issue_types_across_colleges, "analyze_accessibility_trend": self.trend, "get_issue_composition": self.detailed_composition, "detect_accessibility_change": self.detect_change}
        if name not in tools: return {"error": "unknown or unauthorized accessibility tool"}
        try: return tools[name](**args)
        except (TypeError, ValueError) as exc: return {"error": str(exc)}
