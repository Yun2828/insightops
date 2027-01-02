# Evaluation Studio repository boundary

This repository is the developer-facing, general-purpose evaluation platform.
It owns benchmark execution, deterministic grading, trace inspection, model
usage/cost accounting, experiments, and the Studio interface.

The Executive Intelligence Agent is a separate application. The integration
boundary is the normalized `AgentResult` contract in
`docs/AGENT_RESULT_CONTRACT.json`, not a shared executive UI.

The original local demo remains available:

```bash
python3 -m pytest -q
python3 run_eval.py --mode demo --split development
python3 app.py
```

The current migration preserves the local InsightOps adapter for development;
the next cleanup is to replace domain-specific imports with an HTTP adapter to
`POST /api/insightops/run` in the Executive Intelligence repository.
