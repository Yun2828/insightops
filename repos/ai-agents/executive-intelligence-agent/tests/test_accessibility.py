import unittest
from studio.accessibility import AccessibilityEngine, generate_accessibility_dataset
from studio.insightops import AnalyticsEngine, report_schema_valid, default_report
from studio.runtimes import AgentTask, get_runner
from studio.report_store import ReportStore
from studio.executive_benchmark import build_benchmark, score_report


class AccessibilityTests(unittest.TestCase):
    def test_dashboard_dataset(self):
        data = generate_accessibility_dataset()
        self.assertEqual(len(data['rows']), 60)
        self.assertTrue(all(row['content_with_issues'] <= row['total_accessibility_issues'] <= row['total_content_items'] for row in data['rows']))
        engine = AccessibilityEngine(data)
        self.assertEqual(len(engine.issues_by_college()['colleges']), 5)
        self.assertEqual(len(engine.issue_types_across_colleges()['issue_counts']), 10)
        self.assertIn('affected_population', engine.departments()['departments'][0])
        self.assertIn('course_id', engine.course_details()['courses'][0])
        self.assertTrue(engine.high_risk()['risks'])

    def test_executive_report_is_structured(self):
        self.assertTrue(report_schema_valid(default_report(AnalyticsEngine())))

    def test_mock_execution_is_explicit_and_normalized(self):
        result = get_runner('v2').run(AgentTask(execution_mode='mock'))
        self.assertEqual(result.to_dict()['execution_mode'], 'mock')
        self.assertEqual(result.to_dict()['agent_id'], 'executive-intelligence')
        self.assertEqual(result.status, 'completed')

    def test_live_execution_never_falls_back_to_mock(self):
        result = get_runner('v1').run(AgentTask(execution_mode='live'))
        self.assertEqual(result.status, 'error')
        self.assertIn('no Claude client', result.error)

    def test_report_store_is_idempotent_and_persistent(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            store = ReportStore(directory=directory)
            key = store.key('briefing', 'v2', 'v1')
            store.save(key, {'status': 'completed'})
            cached = store.get(key)
            self.assertEqual(cached['result']['status'], 'completed')
            self.assertTrue(cached['fresh'])

    def test_executive_benchmark_has_distinct_grounded_scenarios(self):
        scenarios = build_benchmark(AnalyticsEngine())
        self.assertEqual(len(scenarios), 12)
        self.assertEqual(len({scenario['objective'] for scenario in scenarios}), 12)
        self.assertEqual({scenario['split'] for scenario in scenarios}, {'development', 'held_out'})
        self.assertEqual(score_report(default_report(AnalyticsEngine()), scenarios[0])['status'], 'pass')


if __name__ == '__main__':
    unittest.main()
