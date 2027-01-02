# Refund Support Agent

Standalone reference AI agent for a fictional refund-support workflow. It owns
its scenarios, simulated store tools, prompts, runtime loop, evaluator, tests,
and execution endpoint.

Run the local demo:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/refund-support-agent
python3 run_eval.py --mode demo --split development
```

Run the execution service for Evaluation Studio integration:

```bash
python3 app.py
```

The service exposes `POST /api/agent/run` using the shared
`agent-execution/v1` contract. All default scenarios and actions are simulated;
no real refunds or payments occur.
