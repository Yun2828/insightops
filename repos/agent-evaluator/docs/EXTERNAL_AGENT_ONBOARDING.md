# External-agent onboarding

The Evaluation Studio is an evaluator, not an agent host. A new Studio starts with an empty registry. A developer registers an existing agent with `POST /api/agents`:

```json
{
  "display_name": "Executive Intelligence Agent",
  "purpose": "Synthetic accessibility briefing",
  "adapter": "http",
  "endpoint": "http://127.0.0.1:8765/api/insightops/run",
  "supported_architectures": ["v1_single_prompt", "v2_custom_tools"],
  "input_mapping": {"objective": "objective"},
  "output_mapping": {"report": "report"}
}
```

The Studio stores registration metadata in `data/agents.json`; credentials are referenced by environment-variable name and are not stored as secret values. HTTP agents must use HTTPS or localhost development endpoints. Requests have bounded timeouts.

## Contract

The Studio submits `contract_version: agent-execution/v1`, a task, requested architecture, and execution mode. The agent returns a normalized result containing status, output/report, execution metadata, traces when available, usage when available, latency, cost, errors, and termination reason. `null` or an explicit unavailable marker is used when an agent does not expose telemetry.

Connection testing is `POST /api/agents/test`. Evaluation is `POST /api/evaluate/external`. The latter applies a generic output check and accepts a benchmark-specific scenario/rubric; domain-specific scoring remains outside the core adapter.

The Refund Support Agent is an independent HTTP integration under `repos/ai-agents/refund-support-agent`. It is not required by the registry or benchmark engine. A third HTTP agent can be added without changing core orchestration code.
