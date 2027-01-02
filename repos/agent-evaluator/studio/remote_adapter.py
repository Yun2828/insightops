"""HTTP adapter for evaluating an independently deployed agent application."""
import json
from urllib.request import Request, urlopen
from .contracts import normalize_result


class ExecutiveAgentAPI:
    def __init__(self, base_url="http://127.0.0.1:8765", timeout=30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def run(self, architecture="v2_custom_tools", objective="Prepare an executive accessibility briefing.", execution_mode="mock", confirmed=False):
        body = json.dumps({"architecture": architecture, "objective": objective,
                           "execution_mode": execution_mode, "confirmed": confirmed}).encode()
        request = Request(self.base_url + "/api/insightops/run", data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=self.timeout) as response:
            return normalize_result(json.loads(response.read()), "executive-intelligence", architecture)
