"""Standalone Executive Intelligence application."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from studio.insightops import AnalyticsEngine
from studio.runtimes import AgentTask, get_runner
from studio.config import Settings, create_anthropic_client
from studio.report_store import ReportStore

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json'):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.end_headers(); self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == '/':
            return self.send(200, (ROOT / 'executive.html').read_bytes(), 'text/html; charset=utf-8')
        if path == '/session': return self.send(200, (ROOT / 'session.html').read_bytes(), 'text/html; charset=utf-8')
        if path == '/api/insightops/dashboard':
            engine = AnalyticsEngine()
            period = query.get('period', ['2025-12'])[0]
            college = query.get('college', [''])[0] or None
            department = query.get('department', [''])[0] or None
            selected = engine.accessibility.issues_by_college(period=period, college=college, department=department)
            return self.send(200, {'summary': engine.accessibility.get_dashboard_summary(period=period, college=college, department=department),
                                   'colleges': selected,
                                   'types': engine.accessibility.issue_types_across_colleges(period=period, college=college, department=department),
                                   'trend': engine.accessibility.trend(college=college, department=department),
                                   'composition': engine.accessibility.detailed_composition(college or 'CSM', period=period, department=department)})
        if path == '/api/insightops/departments':
            return self.send(200, AnalyticsEngine().accessibility.departments(college=query.get('college', [''])[0] or None,
                                                                               period=query.get('period', ['2025-12'])[0],
                                                                               department=query.get('department', [''])[0] or None))
        if path == '/api/insightops/reports':
            return self.send(200, ReportStore().history())
        if path == '/api/agent/metadata':
            return self.send(200, {'contract_version': 'agent-execution/v1', 'agent_id': 'executive-intelligence',
                                   'supported_architectures': ['v1_single_prompt', 'v2_custom_tools', 'v3_agent_sdk', 'v4_managed_agents'],
                                   'execution_modes': ['mock', 'offline', 'live']})
        self.send(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path == '/api/executive/session':
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size > 4096: return self.send(413, {'error': 'Request too large'})
                body = json.loads(self.rfile.read(size)); role = body.get('role', 'executive')
                if role not in {'executive', 'accessibility_admin', 'college_leader'}:
                    return self.send(403, {'error': 'Unsupported simulated role'})
                objective = body.get('objective', 'Prepare an executive accessibility briefing.')
                architecture = body.get('architecture', 'v2'); prompt_version = body.get('prompt_version', 'insightops-v1')
                store = ReportStore(); key = store.key(objective, architecture, prompt_version); cached = store.get(key)
                if cached and not body.get('force_refresh', False):
                    return self.send(200, {'session': {'role': role, 'status': 'active'}, 'generation_status': 'cached', 'report': cached['result'].get('report'), 'cache_key': key})
                if not body.get('generate', True):
                    return self.send(200, {'session': {'role': role, 'status': 'active'}, 'generation_status': 'not_started', 'cache_key': key})
                mode = body.get('execution_mode', 'mock'); settings = Settings.from_env(); client = create_anthropic_client(settings) if mode == 'live' else None
                result = get_runner(architecture, engine=AnalyticsEngine(), settings=settings, client=client).run(AgentTask(objective, prompt_version, mode), run_id=key, confirmed=bool(body.get('confirmed', False)))
                data = result.to_dict() | {'generation_status': result.status, 'cache_key': key}
                if result.status == 'completed': store.save(key, data)
                return self.send(200, {'session': {'role': role, 'status': 'active'}, **data})
            except Exception as exc:
                return self.send(400, {'error': f'{type(exc).__name__}: {exc}'})
        if self.path != '/api/insightops/run': return self.send(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size > 4096: return self.send(413, {'error': 'Request too large'})
            body = json.loads(self.rfile.read(size))
            if body.get('contract_version') not in (None, 'agent-execution/v1'):
                return self.send(400, {'error': 'Unsupported contract version'})
            mode = body.get('execution_mode', 'mock')
            objective = body.get('objective', 'Prepare an executive accessibility briefing.')
            prompt_version = body.get('prompt_version', 'insightops-v1')
            architecture = body.get('architecture', 'v2')
            store = ReportStore()
            key = store.key(objective, architecture, prompt_version)
            if not body.get('force_refresh', False):
                cached = store.get(key)
                if cached:
                    cached['cache_hit'] = True
                    return self.send(200, cached['result'] | {'cache_hit': True, 'generation_status': 'cached', 'cache_key': key})
            settings = Settings.from_env()
            client = create_anthropic_client(settings) if mode == 'live' else None
            runner = get_runner(architecture, engine=AnalyticsEngine(), settings=settings, client=client)
            task = AgentTask(objective, prompt_version, mode)
            result = runner.run(task, run_id=body.get('run_id', key),
                                confirmed=bool(body.get('confirmed', False)))
            result_data = result.to_dict() | {'generation_status': 'completed' if result.status == 'completed' else result.status, 'cache_key': key, 'cache_hit': False}
            if result.status == 'completed':
                store.save(key, result_data)
            return self.send(200, result_data)
        except Exception as exc:
            return self.send(400, {'error': f'{type(exc).__name__}: {exc}'})


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8765'))
    print(f'Open http://127.0.0.1:{port} (local only). Press Control-C to stop.')
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
