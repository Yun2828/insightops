# Executive repository boundary

This repository is the customer-facing application. It owns the synthetic
accessibility dataset, deterministic analytics, executive report generation,
agent runtimes, and `executive.html`.

The Evaluation Studio is a separate developer product. It should consume this
application through `POST /api/insightops/run` and the normalized result schema
in `docs/AGENT_RESULT_CONTRACT.json`. It should not share the executive UI.
