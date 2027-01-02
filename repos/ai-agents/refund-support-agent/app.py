"""Standalone Refund Support Agent execution service."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from studio.cases import load_cases
from studio.agent import run_agent

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json'):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == '/api/agent/metadata':
            return self.send(200, {'contract_version': 'agent-execution/v1', 'agent_id': 'refund-support',
                                   'supported_architectures': ['v1_single_prompt', 'v2_custom_tools'],
                                   'execution_modes': ['offline', 'demo', 'live']})
        self.send(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path != '/api/agent/run':
            return self.send(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size > 65536:
                return self.send(413, {'error': 'Request too large'})
            body = json.loads(self.rfile.read(size))
            scenario_id = (body.get('task') or {}).get('scenario_id') or body.get('scenario_id')
            case = next((item for item in load_cases() if item['id'] == scenario_id), None)
            if case is None:
                return self.send(400, {'error': 'A valid scenario_id is required'})
            architecture = body.get('architecture', 'v1_single_prompt')
            mode = body.get('execution_mode', 'offline')
            run_mode = 'claude_baseline' if architecture == 'v1_single_prompt' and mode == 'live' else ('claude' if mode == 'live' else mode)
            return self.send(200, run_agent(case, version=body.get('prompt_version', 'B'), mode=run_mode,
                                            model=body.get('model')))
        except Exception as exc:
            return self.send(400, {'error': f'{type(exc).__name__}: {exc}'})


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8767'))
    print(f'Open http://127.0.0.1:{port} (local only). Press Control-C to stop.')
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
