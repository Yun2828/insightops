"""Durable, idempotent report storage for the executive application."""
import hashlib
import json
import os
import time
from pathlib import Path


class ReportStore:
    def __init__(self, directory=None, max_age_seconds=None):
        self.directory = Path(directory or Path(__file__).resolve().parent.parent / "reports")
        self.directory.mkdir(exist_ok=True)
        self.max_age_seconds = int(max_age_seconds or os.getenv("REPORT_MAX_AGE_SECONDS", "86400"))

    def key(self, objective, architecture, prompt_version):
        value = "|".join((objective, architecture, prompt_version)).encode()
        return hashlib.sha256(value).hexdigest()[:24]

    def _path(self, key):
        return self.directory / f"{key}.json"

    def get(self, key, fresh_only=True):
        path = self._path(key)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text())
        except (OSError, ValueError):
            return None
        age = time.time() - path.stat().st_mtime
        payload["fresh"] = age <= self.max_age_seconds
        if fresh_only and not payload["fresh"]:
            return None
        return payload

    def save(self, key, result):
        payload = {"cache_key": key, "saved_at": time.time(), "result": result}
        path = self._path(key)
        path.write_text(json.dumps(payload, indent=2))
        payload["fresh"] = True
        return payload

    def history(self, limit=20):
        items = []
        for path in sorted(self.directory.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
            try:
                item = json.loads(path.read_text())
                item["fresh"] = time.time() - path.stat().st_mtime <= self.max_age_seconds
                items.append(item)
            except (OSError, ValueError):
                continue
        return items
