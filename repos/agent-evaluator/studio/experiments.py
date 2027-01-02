"""Small persistent comparison records for reproducible evaluation runs."""
import json
from pathlib import Path
import uuid


class ExperimentStore:
    def __init__(self, path=None):
        self.path = Path(path or Path(__file__).resolve().parent.parent / 'experiments' / 'experiments.json')
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def list(self):
        if not self.path.exists(): return []
        try: return json.loads(self.path.read_text())
        except (OSError, ValueError): return []

    def save(self, payload):
        item = dict(payload); item.setdefault('experiment_id', uuid.uuid4().hex[:12]); item.setdefault('created_utc', __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat())
        values = [x for x in self.list() if x.get('experiment_id') != item['experiment_id']]; values.append(item); self.path.write_text(json.dumps(values, indent=2)); return item

    def compare(self, experiment_ids):
        items = [x for x in self.list() if x.get('experiment_id') in experiment_ids]
        return {'experiments': items, 'comparison': [{
            'experiment_id': item.get('experiment_id'), 'pass_rate': item.get('pass_rate'),
            'latency_seconds': item.get('latency_seconds'), 'estimated_cost_usd': item.get('estimated_cost_usd'),
            'execution_mode': item.get('execution_mode'), 'architecture': item.get('architecture')
        } for item in items]}
