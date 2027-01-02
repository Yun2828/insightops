# Agent Evaluator learning guide

Read the project in this order:

1. `studio/contracts.py` — the external agent execution contract.
2. `studio/registry.py` and `studio/adapters.py` — agent onboarding and HTTP connections.
3. `studio/benchmarks.py` — domain-neutral benchmark definitions.
4. `studio/evaluate_external.py` — output scoring.
5. `studio/methodology.py` — traces, annotations, evaluator validation, and quality gates.
6. `studio.html` — the developer workflow.

Domain-specific agents live under `repos/ai-agents/`, not inside this platform.
