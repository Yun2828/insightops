import argparse
import json
from studio.remote_adapter import ExecutiveAgentAPI

p = argparse.ArgumentParser(description="Run a remote Executive Intelligence Agent through its documented API.")
p.add_argument("--url", default="http://127.0.0.1:8765")
p.add_argument("--architecture", choices=["v1", "v2", "v3", "v3_mock"], default="v2")
p.add_argument("--objective", default="Prepare an executive accessibility briefing.")
a = p.parse_args()
print(json.dumps(ExecutiveAgentAPI(a.url).run(a.architecture, a.objective), indent=2))
