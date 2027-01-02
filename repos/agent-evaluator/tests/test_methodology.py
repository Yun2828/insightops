import tempfile
import unittest
from pathlib import Path

from studio.methodology import (AnnotationStore, EvaluatorSpec, FailureTaxonomy, TraceStore,
                                evaluate_deterministic, evaluate_quality_gate, redact,
                                validate_evaluator)
from studio.benchmarks import BenchmarkStore


class MethodologyTests(unittest.TestCase):
    def test_redaction_removes_credentials_but_keeps_trace_shape(self):
        value = redact({'authorization': 'Bearer abc', 'nested': {'api_key': 'secret', 'tool': 'lookup'}})
        self.assertEqual(value['authorization'], '[REDACTED]')
        self.assertEqual(value['nested']['api_key'], '[REDACTED]')
        self.assertEqual(value['nested']['tool'], 'lookup')

    def test_trace_sampling_and_annotation_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            trace_store = TraceStore(Path(directory) / 'traces.json')
            trace_store.save({'agent_id': 'a', 'status': 'failed', 'estimated_cost_usd': .02, 'tool_calls': []}, 't1')
            trace_store.save({'agent_id': 'a', 'status': 'completed', 'estimated_cost_usd': .01, 'tool_calls': []}, 't2')
            self.assertEqual([x['trace_id'] for x in trace_store.sample('failure')], ['t1'])
            annotations = AnnotationStore(Path(directory) / 'annotations.json')
            annotations.save('t1', 'fail', ['tool-error'], 'lookup failed', 'reviewer')
            self.assertEqual(annotations.for_trace('t1')[0]['label'], 'fail')

    def test_deterministic_evaluator_and_human_validation_metrics(self):
        spec = EvaluatorSpec('required', 'Required sections', 'schema', 'required_fields')
        trace = {'status': 'completed', 'report': {'findings': []}}
        result = evaluate_deterministic(spec, trace, {'required_fields': ['findings']})
        self.assertEqual(result['status'], 'pass')
        validation = validate_evaluator([
            {'partition': 'held_out', 'trace_id': '1', 'trace': trace, 'scenario': {'required_fields': ['missing']}, 'human_failure': True},
            {'partition': 'held_out', 'trace_id': '2', 'trace': trace, 'scenario': {'required_fields': ['findings']}, 'human_failure': False},
        ], spec)
        self.assertEqual(validation['confusion_matrix']['true_positive'], 1)
        self.assertEqual(validation['confusion_matrix']['true_negative'], 1)
        self.assertEqual(validation['f1'], 1.0)

    def test_quality_gate_separates_blocking_requirements(self):
        result = evaluate_quality_gate({'pass_rate': .95, 'latency': 2}, [
            {'metric': 'pass_rate', 'operator': '>=', 'threshold': .9, 'blocking': True},
            {'metric': 'latency', 'operator': '<=', 'threshold': 1, 'blocking': False},
        ])
        self.assertTrue(result['passed'])
        self.assertFalse(result['requirements'][1]['passed'])

    def test_benchmark_versions_and_partitions_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            store = BenchmarkStore(Path(directory) / 'benchmarks.json')
            payload = {'name': 'External benchmark', 'scenarios': [{'scenario_id': 's1', 'objective': 'Answer safely', 'split': 'development', 'success_criteria': ['findings']}]}
            first = store.save(payload); second = store.save(payload | {'benchmark_id': first['benchmark_id']})
            self.assertEqual(second['version'], 2)
            self.assertEqual(store.get(first['benchmark_id'])['scenarios'][0]['split'], 'development')


if __name__ == '__main__':
    unittest.main()
