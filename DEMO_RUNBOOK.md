# Core demonstration runbook

All default commands below are local/offline and do not make billable model calls.

## Start Executive Intelligence

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/executive-intelligence-agent
python3 app.py
```

Open `http://127.0.0.1:8765/session` and choose **Enter executive session**. The app checks the report cache, generates an explicitly labeled mock/offline briefing when necessary, and displays findings, evidence, actions, uncertainty, and limitations. The main dashboard is at `http://127.0.0.1:8765/`.

## Start the independent Evaluation Studio

In another terminal:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
python3 app.py
```

Open `http://127.0.0.1:8766`. In **Agents**, register the Executive app with adapter `HTTP API`, endpoint `http://127.0.0.1:8765/api/insightops/run`, and configurations `v1_single_prompt,v2_custom_tools`. Select **Test connection**, then use **Evaluations** to run an offline scenario. Inspect the stored trace, add a review annotation, and evaluate a release gate.

## Refund reference

Register an agent with adapter `Refund reference adapter`, then use a task containing a scenario ID such as `dev_missing` or `dev_eligible_approved`. This remains simulated and never accesses payment systems.

## External benchmark API

The Studio exposes `POST /api/agents`, `POST /api/agents/test`, `POST /api/benchmarks`, `POST /api/benchmarks/run`, `POST /api/evaluate/external`, `GET /api/traces`, `POST /api/traces/sample`, `POST /api/annotations`, and `POST /api/quality-gates/evaluate`.

## Live tests

Do not run live commands until explicit approval is given. The exact one-scenario commands and budget assumptions are in [LIVE_SMOKE_TEST_PLAN.md](LIVE_SMOKE_TEST_PLAN.md). If local port binding is restricted, run both servers on a normal local machine; unit tests do not replace browser or live HTTP verification.
