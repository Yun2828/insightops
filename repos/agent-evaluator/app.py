"""Developer-facing Agent Evaluation Studio only."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from studio.registry import default_registry, validate_registration
from studio.adapters import adapter_for, ConnectionError
from studio.evaluate_external import score_result
from studio.config import Settings, CostController, estimated_run_cost
from studio.methodology import (TraceStore, AnnotationStore, FailureTaxonomy, EvaluatorCatalog,
                                EvaluatorSpec, evaluate_deterministic, validate_evaluator,
                                evaluate_quality_gate, SpendingLedger)
from studio.benchmarks import BenchmarkStore
from studio.experiments import ExperimentStore
from studio.analysis import summarize_results


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json'):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.end_headers(); self.wfile.write(raw)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/': return self.send(200, (Path(__file__).resolve().parent / 'studio.html').read_bytes(), 'text/html; charset=utf-8')
        if path == '/api/agents': return self.send(200, default_registry().list())
        if path == '/api/benchmarks': return self.send(200, BenchmarkStore().list())
        if path == '/api/traces': return self.send(200, TraceStore().search({key: value for key, value in urlparse(self.path).query and [part.split('=', 1) for part in urlparse(self.path).query.split('&') if '=' in part]}))
        if path.startswith('/api/traces/'):
            trace = TraceStore().get(path.rsplit('/', 1)[-1])
            return self.send(200, trace) if trace else self.send(404, {'error': 'Trace not found'})
        if path == '/api/failure-categories': return self.send(200, FailureTaxonomy().list())
        if path == '/api/annotations': return self.send(200, AnnotationStore().collection.all())
        if path == '/api/evaluators': return self.send(200, EvaluatorCatalog().list())
        if path == '/api/spending': return self.send(200, SpendingLedger().summary())
        if path == '/api/developer-insights': return self.send(200, summarize_results(TraceStore().search()))
        if path == '/api/experiments': return self.send(200, ExperimentStore().list())
        self.send(404, {'error': 'Not found'})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size > 65536: return self.send(413, {'error': 'Request too large'})
            body = json.loads(self.rfile.read(size))
            if path == '/api/agents':
                spec = validate_registration(body)
                registry = default_registry()
                registry.register(spec)
                return self.send(201, spec.to_dict())
            if path.startswith('/api/agents/') and path.endswith('/delete'):
                default_registry().remove(path.split('/')[3])
                return self.send(200, {'removed': True})
            if path.startswith('/api/agents/') and path.endswith('/update'):
                agent_id = path.split('/')[3]
                return self.send(200, default_registry().update(agent_id, body).to_dict())
            if path == '/api/agents/test':
                spec = default_registry().get(body['agent_id'])
                result = adapter_for(spec).test_connection()
                return self.send(200, result)
            if path == '/api/evaluate/external':
                spec = default_registry().get(body['agent_id'])
                if body.get('execution_mode', 'offline') == 'live':
                    if not body.get('confirmed', False):
                        return self.send(409, {'error': 'Live evaluation requires explicit confirmation.', 'estimated_cost_usd': estimated_run_cost(Settings.from_env())})
                    settings = Settings.from_env()
                    CostController(settings).authorize(estimated_run_cost(settings), confirmed=True)
                scenario = body.get('scenario', {})
                task = dict(body.get('task') or {})
                task['agent_id'] = spec.agent_id
                result = adapter_for(spec).execute(task, body.get('architecture', spec.supported_architectures[0]),
                                                  body.get('execution_mode', 'offline'), bool(body.get('confirmed', False)))
                evaluation = score_result(result, scenario)
                trace = TraceStore().save(result | {'evaluation': evaluation})
                SpendingLedger().record(trace['trace_id'], trace.get('estimated_cost_usd'), trace.get('actual_cost_usd'), trace.get('runtime_id'), trace.get('model'))
                return self.send(200, {'result': trace, 'evaluation': evaluation})
            if path == '/api/annotations':
                return self.send(201, AnnotationStore().save(body['trace_id'], body['label'], body.get('categories'), body.get('notes', ''), body.get('reviewer_id'), body.get('event_ids'), body.get('annotation_id')))
            if path == '/api/failure-categories':
                return self.send(201, FailureTaxonomy().create(body['name'], body.get('description', ''), body.get('severity', 'medium')))
            if path == '/api/evaluators':
                spec = EvaluatorSpec(body['evaluator_id'], body['name'], body['target_failure_mode'], body['kind'], body.get('instructions', ''), body.get('expected_behavior', ''), body.get('version', 1), body.get('examples', []))
                return self.send(201, EvaluatorCatalog().save(spec))
            if path == '/api/evaluators/run':
                spec = next((item for item in EvaluatorCatalog().list() if item['evaluator_id'] == body['evaluator_id']), None)
                if not spec: return self.send(404, {'error': 'Evaluator not found'})
                return self.send(200, evaluate_deterministic(spec, body.get('trace', {}), body.get('scenario', {})))
            if path == '/api/evaluators/validate':
                spec = next((item for item in EvaluatorCatalog().list() if item['evaluator_id'] == body['evaluator_id']), None)
                if not spec: return self.send(404, {'error': 'Evaluator not found'})
                return self.send(200, validate_evaluator(body.get('records', []), spec, body.get('partition', 'held_out')))
            if path == '/api/quality-gates/evaluate':
                return self.send(200, evaluate_quality_gate(body.get('metrics', {}), body.get('requirements', [])))
            if path == '/api/traces/sample':
                return self.send(200, TraceStore().sample(body.get('strategy', 'random'), body.get('limit', 10), body.get('seed', 0), body.get('filters')))
            if path == '/api/benchmarks':
                return self.send(201, BenchmarkStore().save(body))
            if path == '/api/benchmarks/run':
                benchmark = BenchmarkStore().get(body['benchmark_id'])
                if not benchmark: return self.send(404, {'error': 'Benchmark not found'})
                execution_mode = body.get('execution_mode', 'offline')
                if execution_mode == 'live':
                    settings = Settings.from_env()
                    estimated = estimated_run_cost(settings)
                    if not body.get('confirmed', False):
                        return self.send(409, {'error': 'Live benchmark evaluation requires explicit confirmation.', 'estimated_cost_usd': estimated})
                    CostController(settings).authorize(estimated, confirmed=True)
                spec = default_registry().get(body['agent_id']); adapter = adapter_for(spec); runs = []
                selected = [scenario for scenario in benchmark['scenarios'] if body.get('split', 'all') == 'all' or scenario['split'] == body.get('split', 'development')]
                for scenario in selected:
                    task = dict(scenario.get('input') or {}); task['objective'] = scenario['objective']; task['scenario_id'] = scenario['scenario_id']; task['agent_id'] = spec.agent_id
                    result = TraceStore().save(adapter.execute(task, body.get('architecture', spec.supported_architectures[0]), execution_mode, bool(body.get('confirmed', False))))
                    evaluation = score_result(result, {'required_report_fields': scenario.get('success_criteria', []), 'requires_evidence': False})
                    result = TraceStore().save(result | {'evaluation': evaluation})
                    runs.append({'scenario_id': scenario['scenario_id'], 'result': result, 'evaluation': evaluation})
                return self.send(200, {'benchmark_id': benchmark['benchmark_id'], 'version': benchmark['version'], 'runs': runs})
            if path == '/api/experiments': return self.send(201, ExperimentStore().save(body))
            if path == '/api/experiments/compare': return self.send(200, ExperimentStore().compare(body.get('experiment_ids', [])))
            if path == '/api/traces/export': return self.send(200, {'traces': TraceStore().search(body.get('filters', {}))})
            return self.send(404, {'error': 'Not found'})
        except Exception as exc:
            return self.send(400, {'error': f'{type(exc).__name__}: {exc}'})


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8766'))
    print(f'Open http://127.0.0.1:{port} (local only). Press Control-C to stop.')
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
