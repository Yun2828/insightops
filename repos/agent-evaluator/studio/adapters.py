"""Adapters for agents built outside the Evaluation Studio."""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from .contracts import normalize_result


class ConnectionError(RuntimeError):
    pass


def _map_fields(value, mapping):
    if not mapping:
        return dict(value)
    mapped = dict(value)
    for source, target in mapping.items():
        if source in value:
            mapped[target] = value[source]
            if target != source:
                mapped.pop(source, None)
    return mapped


class HTTPAgentAdapter:
    contract_version = "agent-execution/v1"

    def __init__(self, endpoint, timeout=30, headers=None, input_mapping=None, output_mapping=None):
        self.endpoint = endpoint
        self.timeout = min(int(timeout), 60)
        self.headers = {"Content-Type": "application/json", **(headers or {})}
        self.input_mapping = input_mapping or {}
        self.output_mapping = output_mapping or {}

    def execute(self, task, architecture="v1_single_prompt", execution_mode="mock", confirmed=False):
        mapped_task = _map_fields(task, self.input_mapping)
        payload = {"contract_version": self.contract_version, "task": mapped_task,
                   "objective": mapped_task.get("objective", task.get("objective", "")), "architecture": architecture,
                   "execution_mode": execution_mode, "confirmed": confirmed} | mapped_task
        started = time.monotonic()
        request = Request(self.endpoint, data=json.dumps(payload).encode(), headers=self.headers, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read())
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise ConnectionError(str(exc)) from exc
        result = _map_fields(normalize_result(result, task.get("agent_id", "external-agent"), architecture), self.output_mapping)
        result.setdefault("latency_seconds", round(time.monotonic() - started, 4))
        return result

    def test_connection(self):
        result = self.execute({"agent_id": "connection-test", "objective": "Connection test; do not perform a billable run."}, execution_mode="offline")
        return {"ok": result.get("status") not in {"error", "unavailable"}, "status": result.get("status"), "contract_version": self.contract_version}


def adapter_for(spec):
    if spec.adapter == "http":
        headers = {}
        if spec.auth_env_var:
            token = os.getenv(spec.auth_env_var)
            if not token:
                raise ConnectionError(f"Missing credential environment variable: {spec.auth_env_var}")
            headers["Authorization"] = f"Bearer {token}"
        return HTTPAgentAdapter(spec.endpoint, input_mapping=spec.input_mapping, output_mapping=spec.output_mapping, headers=headers)
    raise ConnectionError(f"No external adapter is configured for {spec.adapter!r}")
