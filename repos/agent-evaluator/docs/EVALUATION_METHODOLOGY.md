# Evaluation methodology

The Studio evaluates product-specific behavior, not an unexplained general intelligence score. A connected agent returns an observable result, the Studio stores a redacted trace, a human can annotate it, and deterministic evaluators or release gates can be applied to the result.

## Lifecycle

1. Register an external agent through the Agents page or `POST /api/agents`.
2. Execute a realistic input through `POST /api/evaluate/external`.
3. Store the normalized result with `TraceStore`; credentials are redacted and private chain-of-thought is never requested.
4. Sample traces with `random`, `failure`, `high_cost`, `high_latency`, or `tool_outlier` strategies.
5. Add a human annotation through `POST /api/annotations` with `pass`, `fail`, or `uncertain`, failure categories, notes, and selected event IDs.
6. Create reusable failure categories through `POST /api/failure-categories`.
7. Define deterministic evaluators through `POST /api/evaluators`.
8. Validate an evaluator against human-labeled `training`, `development`, or `held_out` records through `POST /api/evaluators/validate`. Failure is the positive class; the response includes TP, TN, FP, FN, precision, recall, F1, and disagreements.
9. Evaluate release requirements through `POST /api/quality-gates/evaluate` or the non-billable `run_quality_gate.py` command.

Benchmarks can be created/versioned with `POST /api/benchmarks` and executed by split through `POST /api/benchmarks/run`. External results are persisted as traces before scoring.

## Trace contract

Traces preserve available input, output, events, tool calls, errors, latency, usage, cost, model, runtime, and session metadata. Missing provider telemetry is not converted to zero; it remains absent or unavailable. Trace redaction removes common credentials such as API keys, bearer tokens, authorization headers, cookies, passwords, and secrets.

## Evaluator policy

Deterministic evaluators are preferred for required fields, statuses, tool authorization, numerical tolerances, and state transitions. The current reusable examples include required report fields, forbidden tools, and completed status. LLM-as-a-judge is intentionally not enabled by default; adding it requires explicit budget authorization, versioned prompts, and validation against human labels.

## Release gates

Requirements use a metric, operator (`>=`, `<=`, or `==`), threshold, and `blocking` flag. Missing metrics fail the individual requirement. Nonblocking failures are reported but do not prevent the overall gate from passing. This supports gates such as minimum pass rate, maximum latency, maximum cost, zero unauthorized actions, or required report-section coverage.

## Current limitations

The current implementation persists traces, annotations, categories, and evaluator definitions as local JSON files. It does not yet provide a full browser annotation editor, edit/remove agent controls, benchmark authoring/versioning, clustering, monitoring ingestion, or an LLM judge. Those are distinct follow-up features, not silently simulated.
