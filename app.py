"""Local-only dashboard and JSON API; no account or public deployment."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from studio.cases import load_cases
from studio.runner import run_suite, list_reports, ROOT
from studio.insightops_eval import run_benchmark, save_benchmark

class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind='application/json'):
        raw = data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/': return self.send(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/executive': return self.send(200,(ROOT/'executive.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/studio': return self.send(200,(ROOT/'studio.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/api/cases': return self.send(200,load_cases())
        if path=='/api/insightops/cases':
            from studio.insightops_eval import benchmark_cases
            return self.send(200, benchmark_cases())
        if path=='/api/insightops/dashboard':
            from studio.insightops import AnalyticsEngine
            engine = AnalyticsEngine()
            return self.send(200, {
                'summary': engine.accessibility.get_dashboard_summary(),
                'colleges': engine.accessibility.issues_by_college(),
                'types': engine.accessibility.issue_types_across_colleges(),
                'trend': engine.accessibility.trend(),
                'composition': engine.accessibility.detailed_composition('CSM'),
            })
        if path=='/api/reports':
            items=[]
            for f in list_reports()[:30]:
                try: items.append(json.loads(f.read_text()))
                except (OSError,ValueError): continue
            return self.send(200,items)
        self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path not in ('/api/run', '/api/insightops/run'): return self.send(404,{'error':'Not found'})
        origin=self.headers.get('Origin')
        host=self.headers.get('Host','')
        if origin and origin != 'http://'+host: return self.send(403,{'error':'Invalid origin'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size>4096: return self.send(413,{'error':'Request too large'})
            body=json.loads(self.rfile.read(size))
            if self.path == '/api/insightops/run':
                result = run_benchmark(architecture=body.get('architecture','v1'), limit=int(body.get('limit',1)), confirmed=bool(body.get('confirm_cost',False)))
                save_benchmark(result, ROOT)
            else:
                result=run_suite(split=body.get('split','development'), versions=body.get('versions',['A','B']),mode=body.get('mode','demo'),model=body.get('model') or None,trials=int(body.get('trials',1)))
            return self.send(200,result)
        except Exception as exc:
            return self.send(400,{'error':f'{type(exc).__name__}: {exc}'})

if __name__=='__main__':
    port = int(os.getenv('PORT', '8765'))
    print(f'Open http://127.0.0.1:{port} (local only). Press Control-C to stop.')
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
