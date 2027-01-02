# Project status

## Working

- Existing support-agent demo and regression suite: 7 tests pass.
- InsightOps synthetic 24-month dataset and deterministic analytics.
- Screenshot-informed synthetic accessibility dataset: five fictional colleges, twelve monthly scans, ten issue types, fixed issues, content totals, and evidence IDs.
- V1 single-prompt and V2 explicit tool-loop interfaces with normalized results.
- V3 Managed Agents adapter boundary that reports unavailable without credentials/SDK.
- 30 benchmark scenarios, deterministic schema/evidence/tool checks, JSON reports.
- Local CLI and dashboard smoke-test endpoint.
- Cost defaults, model allowlist, run/experiment/project budget enforcement.

## Not claimed

No live Anthropic results were generated, no Managed Agents session was created,
and no benchmark improvement is claimed. The current benchmark uses local mock
responses so its cost is $0.00 and it tests plumbing/evaluation behavior.

## Next implementation slice

Install/verify the official Managed Agents SDK for the target account, then add
the documented agent/environment/session/event adapter. After that, add a
FastAPI/React surface only if the product needs it; the current Python dashboard
keeps the original project runnable with no new dependencies.
