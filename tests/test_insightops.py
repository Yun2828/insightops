import unittest
from studio.config import Settings, CostController, BudgetExceeded, validate_model
from studio.insightops import AnalyticsEngine, report_schema_valid
from studio.runtimes import BaselineRunner, CustomToolRunner, ManagedAgentsRunner, AgentTask
from studio.insightops_eval import benchmark_cases, evaluate_result, run_benchmark


class InsightOpsTests(unittest.TestCase):
    def test_synthetic_dataset_is_deterministic_and_read_only(self):
        engine = AnalyticsEngine()
        self.assertEqual(len(engine.rows), 24)
        result = engine.compare_time_periods("participation_engineering")
        self.assertIn("evidence_ids", result)
        self.assertIn("error", engine.call("delete_everything", {}))

    def test_v1_and_v2_share_normalized_result_shape(self):
        task = AgentTask()
        for runner in (BaselineRunner(), CustomToolRunner()):
            result = runner.run(task).to_dict()
            self.assertEqual(result["status"], "completed")
            self.assertTrue(report_schema_valid(result["report"]))
            self.assertIn("architecture", result)
            self.assertIn("events", result)
            self.assertGreaterEqual(result["estimated_cost_usd"], 0)

    def test_managed_agents_does_not_fake_success(self):
        result = ManagedAgentsRunner().run(AgentTask()).to_dict()
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["termination_reason"], "managed_agents_unavailable")

    def test_budget_and_model_policy(self):
        with self.assertRaises(ValueError):
            validate_model("claude-sonnet-expensive", Settings())
        with self.assertRaises(BudgetExceeded):
            CostController(Settings(max_run_cost_usd=0.01)).authorize(0.02)

    def test_benchmark_has_30_cases_and_local_cost_is_zero(self):
        self.assertEqual(len(benchmark_cases()), 30)
        report = run_benchmark("v2", limit=2, confirmed=True)
        self.assertEqual(report["cases"], 2)
        self.assertEqual(report["spent_usd"], 0.0)
        self.assertTrue(all(r["evaluation"]["status"] == "pass" for r in report["results"]))


if __name__ == "__main__":
    unittest.main()
