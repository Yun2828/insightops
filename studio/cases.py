"""Synthetic fixtures: each execution receives its own store instance."""
from pathlib import Path
import json

def load_cases():
    return json.loads((Path(__file__).resolve().parent.parent / 'data' / 'cases.json').read_text())
