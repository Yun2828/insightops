# Agent Evaluator

General-purpose developer platform for onboarding and evaluating agents built
in separate repositories. It owns registration, HTTP adapters, benchmarks,
deterministic scoring, traces, annotations, cost controls, and comparisons.

The platform does not contain domain-specific agent business logic. Connect an
agent through its versioned HTTP execution contract, then evaluate it here.

Run locally:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
python3 app.py
```

Open `http://127.0.0.1:8766`.
