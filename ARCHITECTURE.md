# InsightOps architecture

InsightOps extends the original Agent Evaluation Studio rather than replacing
it. The existing `studio.runner.run_suite` and support-agent demo remain intact.
The new executive-intelligence vertical slice lives beside them:

```mermaid
flowchart LR
  UI[index.html / local API] --> B[run_insightops.py or app.py]
  B --> R[Normalized AgentRunner]
  R --> V1[V1 single prompt]
  R --> V2[V2 custom tool loop]
  R --> V3[V3 Managed Agents adapter]
  V1 --> A[AnalyticsEngine]
  V2 --> A
  V3 --> A
  A --> D[Synthetic 24-month dataset]
  R --> E[Deterministic evaluator]
  E --> J[JSON run reports]
```

V1 uses one prompt and a deterministic snapshot. V2 implements the Claude
Messages API loop explicitly. V3 is an honest integration boundary: without a
configured official Managed Agents client it returns `unavailable`; the local
mock is named separately and is never presented as a genuine managed run.

Cost policy is centralized in `studio/config.py`. Local/mock runs are the
default, live calls are opt-in, models other than Haiku 5.5 require explicit
configuration, and run/experiment/project limits are checked before execution.

## Current scope and deferred work

Implemented: synthetic analytics, read-only tools, report schema, V1/V2
runtimes, Managed Agents boundary, 30 benchmark cases, deterministic checks,
cost estimates, JSON persistence, CLI, and dashboard smoke-test endpoint.

Deferred until the corresponding official SDK/API access is available:
genuine Managed Agents session creation and event streaming, remote MCP
deployment, authentication, scheduled execution, a React frontend, and
LLM-based qualitative judging. These are intentionally not simulated as live
features.
