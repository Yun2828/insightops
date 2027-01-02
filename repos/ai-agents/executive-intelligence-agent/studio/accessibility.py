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

DEPARTMENTS = {
    "CENG": ["Computer Engineering", "Mechanical Engineering", "Civil Engineering"],
    "OCOB": ["Accounting", "Management", "Marketing"],
    "CSM": ["Computer Science", "Mathematics", "Physics"],
    "CAED": ["Architecture", "City Planning", "Construction Management"],
    "CLA": ["English", "History", "Psychology"],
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
            severity = "critical" if total / max(content, 1) > .7 else "high" if total / max(content, 1) > .65 else "medium"
            content_with_issues = round(min(content, total, content * min(0.62, 0.25 + total / max(content, 1))))
            rows.append({"scan_date": month, "college_code": college, "college_name": config["name"], "department": DEPARTMENTS[college][month_index % 3], "course_id": f"{college}-{month_index % 3 + 1:03d}", "total_content_items": content, "total_accessibility_issues": total, "fixed_issues": fixed, "content_with_issues": content_with_issues, "issue_counts": issue_counts, "severity": severity, "affected_population": round(content * (0.08 + college_index * .01)), "remediation_status": "improving" if fixed / max(total, 1) > .035 else "needs_attention"})
    return {"version": "accessibility-synthetic-v2", "grain": "college-month", "rows": rows, "issue_types": ISSUE_TYPES, "departments": DEPARTMENTS, "synthetic": True}


class AccessibilityEngine:
    def __init__(self, dataset=None):
        self.dataset = dataset or generate_accessibility_dataset()
        self.rows = self.dataset["rows"]

    def _rows(self, college=None, period=None, department=None):
        return [r for r in self.rows if (college is None or r["college_code"] == college) and (period is None or r["scan_date"] == period) and (department is None or r["department"] == department)]

    def get_dashboard_summary(self, period="2025-12", college=None, department=None):
        rows = self._rows(period=period, college=college, department=department)
        issues = sum(r["total_accessibility_issues"] for r in rows); fixed = sum(r["fixed_issues"] for r in rows); affected = sum(r["content_with_issues"] for r in rows); content = sum(r["total_content_items"] for r in rows)
        prior = self._rows(period="2025-11", college=college, department=department)
        prior_issues = sum(r["total_accessibility_issues"] for r in prior)
        return {"period": period, "total_accessibility_issues": issues, "fixed_issues": fixed, "content_with_issues": affected, "total_content_items": content, "content_affected_pct": round(affected / content * 100, 2) if content else None, "issue_rate_per_100_items": round(issues / content * 100, 2) if content else None, "remediation_rate_pct": round(fixed / issues * 100, 2) if issues else None, "month_over_month_issue_change_pct": round((issues - prior_issues) / prior_issues * 100, 2) if prior_issues else None, "estimated_affected_population": sum(r["affected_population"] for r in rows), "severity_counts": {level: sum(1 for r in rows if r["severity"] == level) for level in ("critical", "high", "medium")}, "metric_definitions": {"total_accessibility_issues": "Total detected issue instances; one content item may contain multiple issues.", "content_with_issues": "Content items with at least one issue; this is a different unit from issue instances.", "issue_rate_per_100_items": "Issue instances per 100 scanned content items.", "remediation_rate_pct": "Fixed issue instances divided by detected issue instances."}, "evidence_ids": [f"accessibility:summary:{period}"]}

    def issues_by_college(self, period="2025-12", college=None, department=None):
        values = [{"college_code": r["college_code"], "college_name": r["college_name"], "issues": r["total_accessibility_issues"], "fixed": r["fixed_issues"], "issue_rate_per_100_items": round(r["total_accessibility_issues"] / r["total_content_items"] * 100, 2), "content_affected_pct": round(r["content_with_issues"] / r["total_content_items"] * 100, 2), "remediation_rate_pct": round(r["fixed_issues"] / r["total_accessibility_issues"] * 100, 2) if r["total_accessibility_issues"] else None, "affected_population": r["affected_population"], "severity": r["severity"], "evidence_id": f"accessibility:{r['college_code']}:{period}"} for r in self._rows(period=period, college=college, department=department)]
        return {"period": period, "colleges": values, "evidence_ids": [v["evidence_id"] for v in values]}

    def issue_types_across_colleges(self, period="2025-12", college=None, department=None):
        totals = {issue_type: 0 for issue_type in ISSUE_TYPES}
        for row in self._rows(period=period, college=college, department=department):
            for issue_type, count in row["issue_counts"].items(): totals[issue_type] += count
        return {"period": period, "issue_counts": totals, "evidence_ids": [f"accessibility:types:{period}"]}

    def trend(self, college=None, department=None):
        points = []
        for period in _months():
            rows = self._rows(college=college, period=period, department=department)
            points.append({"period": period, "issues": sum(r["total_accessibility_issues"] for r in rows), "fixed": sum(r["fixed_issues"] for r in rows)})
        return {"college": college or "all", "points": points, "evidence_ids": [f"accessibility:trend:{college or 'all'}"]}

    def detailed_composition(self, college="CSM", period="2025-12", department=None):
        rows = self._rows(college=college, period=period, department=department)
        if not rows: raise ValueError("unknown college or period")
        return {"college": college, "period": period, "issue_counts": rows[0]["issue_counts"], "evidence_ids": [f"accessibility:composition:{college}:{period}"]}

    def departments(self, college=None, period="2025-12", department=None):
        rows = self._rows(period=period, college=college, department=department)
        values = [{"college_code": row["college_code"], "department": row["department"], "issues": row["total_accessibility_issues"], "severity": row["severity"], "affected_population": row["affected_population"], "remediation_status": row["remediation_status"], "evidence_id": f"accessibility:department:{row['college_code']}:{row['department']}:{period}"} for row in rows]
        return {"period": period, "departments": values, "evidence_ids": [x["evidence_id"] for x in values]}

    def course_details(self, course_id=None, period="2025-12"):
        rows = [row for row in self._rows(period=period) if course_id is None or row["course_id"] == course_id]
        if not rows: raise ValueError("unknown course")
        return {"period": period, "courses": [{"course_id": row["course_id"], "college_code": row["college_code"], "department": row["department"], "issues": row["total_accessibility_issues"], "content_items": row["total_content_items"], "affected_population": row["affected_population"], "evidence_id": f"accessibility:course:{row['course_id']}:{period}"} for row in rows]}

    def high_risk(self, period="2025-12", limit=10):
        rows = sorted(self._rows(period=period), key=lambda row: (row["severity"] == "critical", row["total_accessibility_issues"]), reverse=True)[:int(limit)]
        return {"period": period, "risks": [{"college_code": row["college_code"], "department": row["department"], "severity": row["severity"], "issues": row["total_accessibility_issues"], "affected_population": row["affected_population"], "remediation_status": row["remediation_status"], "evidence_id": f"accessibility:risk:{row['college_code']}:{period}"} for row in rows]}

    def detect_change(self, college="CSM", metric="total_accessibility_issues", current_period="2025-12", prior_period="2025-11"):
        current_rows = self._rows(college=college, period=current_period); prior_rows = self._rows(college=college, period=prior_period)
        if not current_rows or not prior_rows: raise ValueError("unknown college or period")
        current = current_rows[0][metric]; prior = prior_rows[0][metric]
        return {"college": college, "metric": metric, "current_period": current_period, "prior_period": prior_period, "current": current, "prior": prior, "absolute_change": current - prior, "percent_change": round((current - prior) / prior, 4) if prior else None, "evidence_ids": [f"accessibility:change:{college}:{prior_period}:{current_period}"]}

    def call(self, name, args):
        tools = {"get_accessibility_summary": self.get_dashboard_summary, "get_issues_by_college": self.issues_by_college, "get_issue_types": self.issue_types_across_colleges, "analyze_accessibility_trend": self.trend, "get_issue_composition": self.detailed_composition, "detect_accessibility_change": self.detect_change, "compare_accessibility_departments": self.departments, "get_accessibility_course_details": self.course_details, "get_high_risk_accessibility_issues": self.high_risk}
        if name not in tools: return {"error": "unknown or unauthorized accessibility tool"}
        try: return tools[name](**args)
        except (TypeError, ValueError) as exc: return {"error": str(exc)}
