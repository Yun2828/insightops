"""Deterministic result analysis for the developer-facing workflow."""


def summarize_results(traces):
    traces = list(traces or [])
    passed = sum(1 for trace in traces if (trace.get('evaluation') or {}).get('status') == 'pass')
    failed = len(traces) - passed
    criteria = {}
    categories = {}
    for trace in traces:
        evaluation = trace.get('evaluation') or {}
        for check in evaluation.get('checks', []):
            if not check.get('passed', False): criteria[check.get('name', 'unknown')] = criteria.get(check.get('name', 'unknown'), 0) + 1
        for annotation in trace.get('annotations', []):
            for category in annotation.get('categories', []): categories[category] = categories.get(category, 0) + 1
    actions = []
    for name, count in sorted(criteria.items(), key=lambda item: item[1], reverse=True):
        actions.append({'priority': 'high' if count >= 2 else 'medium', 'cause_hypothesis': f'{name} failed in {count} evaluation(s)', 'recommended_action': f'Inspect the traces for {name} and update the agent or evaluator only after confirming the failure.'})
    return {'scenario_count': len(traces), 'pass_count': passed, 'fail_count': failed, 'pass_rate': passed / len(traces) if traces else None, 'failed_criteria': criteria, 'failure_categories': categories, 'developer_insights': [f'{name} failed {count} time(s).' for name, count in criteria.items()], 'recommended_actions': actions}
