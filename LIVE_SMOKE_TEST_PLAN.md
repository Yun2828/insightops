# Minimal live smoke-test plan

No live request has been made. These commands require explicit approval because they can consume Anthropic credits. They use the configured cheapest model, one scenario, and no full benchmark suite.

## Preconditions

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/executive-intelligence-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY='...'
export ANTHROPIC_MODEL=claude-haiku-5-5
export MAX_RUN_COST_USD=0.05
export MAX_AGENT_ITERATIONS=2
```

## Executive V1 smoke test

```bash
python3 -c 'from studio.runtimes import AgentTask,get_runner; from studio.config import Settings,create_anthropic_client; from studio.insightops import AnalyticsEngine; s=Settings.from_env(); r=get_runner("v1",engine=AnalyticsEngine(),settings=s,client=create_anthropic_client(s)).run(AgentTask("Return a short evidence-grounded accessibility overview.",execution_mode="live"),run_id="live-exec-v1-smoke",confirmed=True); print(r.to_dict())'
```

Expected evidence: one Messages API request, `architecture=v1_single_prompt`, a structured report, token usage, latency, and a non-null estimated cost.

## Executive V2 smoke test

```bash
python3 -c 'from studio.runtimes import AgentTask,get_runner; from studio.config import Settings,create_anthropic_client; from studio.insightops import AnalyticsEngine; s=Settings.from_env(); r=get_runner("v2",engine=AnalyticsEngine(),settings=s,client=create_anthropic_client(s)).run(AgentTask("Investigate the latest accessibility risk and cite evidence.",execution_mode="live"),run_id="live-exec-v2-smoke",confirmed=True); print(r.to_dict())'
```

Expected evidence: one or more Messages requests, observable allowlisted tool calls/results, a structured report, bounded termination, token usage, latency, and cost.

## Refund V1/V2 smoke test

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
source .venv/bin/activate
export ANTHROPIC_API_KEY='...'
export ANTHROPIC_MODEL=claude-haiku-5-5
python3 -c 'from studio.cases import load_cases; from studio.agent import run_agent; c=next(x for x in load_cases() if x["id"]=="dev_missing"); print(run_agent(c,version="B",mode="claude_baseline",model="claude-haiku-5-5"))'
python3 -c 'from studio.cases import load_cases; from studio.agent import run_agent; c=next(x for x in load_cases() if x["id"]=="dev_missing"); print(run_agent(c,version="B",mode="claude",model="claude-haiku-5-5"))'
```

Expected evidence: V1 has no tool calls; V2 has tool calls and simulated Store results; neither can move real money.

The configured per-run cap is `$0.05`; the exact provider charge depends on actual token usage and current pricing. Stop after these four single-case smoke tests and review results before any broader experiment.
