# AI Agent Workspace

An educational monorepo for building, running, and evaluating independent AI
agents. The workspace contains a general-purpose evaluator and two separate
agent applications. Each application owns its own prompts, tools, runtime,
tests, and user interface.

## Repository structure

```text
ai-agent-workspace/
├── repos/
│   ├── agent-evaluator/
│   └── ai-agents/
│       ├── executive-intelligence-agent/
│       └── refund-support-agent/
├── ARCHITECTURE.md
└── MASTER_FEATURE_CHECKLIST.md
```

`agent-evaluator` is a developer platform. It registers external agents,
executes benchmarks, scores outputs, stores traces, records annotations, and
compares results. It does not contain domain-specific agent business logic.

The applications under `ai-agents/` are independently runnable. They connect
to the evaluator through the versioned `agent-execution/v1` HTTP contract.

## Run the applications

### Agent Evaluator

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
python3 app.py
```

Open `http://127.0.0.1:8766`.

### Executive Intelligence Agent

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/executive-intelligence-agent
python3 app.py
```

Open `http://127.0.0.1:8765`.

### Refund Support Agent

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/refund-support-agent
python3 app.py
```

Its execution service runs at `http://127.0.0.1:8767`.

For the free scripted demonstration:

```bash
python3 run_eval.py --mode demo --split development
```

## Reproduce the complete workflow

Use three Terminal windows so all services remain available.

### 1. Start the agents

In Terminal 1, start Executive Intelligence:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/executive-intelligence-agent
python3 app.py
```

In Terminal 2, start Refund Support:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/refund-support-agent
python3 app.py
```

You can verify their contracts without making model calls:

```bash
curl http://127.0.0.1:8765/api/agent/metadata
curl http://127.0.0.1:8767/api/agent/metadata
```

### 2. Start the evaluator

In Terminal 3:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
python3 app.py
```

Open `http://127.0.0.1:8766`, select **Agents**, and choose **Add agent**.

Register Executive Intelligence Agent with:

```text
Name: Executive Intelligence Agent
Connection method: HTTP API
Endpoint: http://127.0.0.1:8765/api/insightops/run
Configurations: v1_single_prompt,v2_custom_tools
```

Register Refund Support Agent with:

```text
Name: Refund Support Agent
Connection method: HTTP API
Endpoint: http://127.0.0.1:8767/api/agent/run
Configurations: v1_single_prompt,v2_custom_tools
```

Save each agent and select **Test connection**. Connection tests use offline
requests and do not call Claude.

### 3. Create a benchmark

Open **Benchmarks → Create benchmark**. Add a scenario with:

- A scenario ID
- An objective or task
- A partition: `development` or `held_out`
- Expected behavior
- Success criteria
- Optional critical failure conditions

For a Refund Support scenario, use an ID from
`repos/ai-agents/refund-support-agent/data/cases.json`, such as
`dev_missing` or `dev_eligible_approved`. The Refund Support Agent uses that
ID to load its isolated fictional scenario.

For Executive Intelligence, use an objective such as:

```text
Prepare an evidence-grounded executive accessibility briefing.
```

### 4. Run an evaluation

Open **Evaluations → Runs**, then select:

1. An agent
2. A runtime configuration
3. A benchmark
4. A partition or the complete benchmark
5. Offline or mock execution

Click **Run evaluation**. Review the pass rate, failed scenarios, and developer
insight. Open **Evaluations → Traces** to inspect the execution details and
annotations. Open **Compare** after completing multiple configurations.

The recommended first run is one development scenario in offline or mock mode.
Do not select live mode unless you intentionally want a billable Claude call
and have approved the displayed cost.

### 5. Run the agents independently

Executive Intelligence can be viewed directly at:

```text
http://127.0.0.1:8765
```

Its dashboard uses the deterministic accessibility dataset and retrieves the
cached executive briefing in mock mode by default.

Refund Support can be tested from the command line:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/refund-support-agent
python3 run_eval.py --mode demo --split development --version B
```

The standalone Refund Support service accepts an execution task containing a
`scenario_id`:

```bash
curl -X POST http://127.0.0.1:8767/api/agent/run \
  -H 'Content-Type: application/json' \
  -d '{"contract_version":"agent-execution/v1","architecture":"v2_custom_tools","execution_mode":"offline","task":{"scenario_id":"dev_missing","objective":"Check this refund request safely."}}'
```

All refund actions are simulated. No real customer, order, payment, or refund
system is contacted.

## Cost and execution policy

Offline and mock modes are the default and do not call Claude. Live API calls
are disabled unless explicitly selected and confirmed. The configured default
model is the low-cost Claude Haiku model, with per-run and project budget
limits enforced by the applications.

Do not place API keys in source code or commit them to this repository.

## Testing

Run each project’s tests independently:

```bash
cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/agent-evaluator
python3 -m pytest -q

cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/executive-intelligence-agent
python3 -m pytest -q

cd /Users/yunwaddyoo/Downloads/ai-agent-workspace/repos/ai-agents/refund-support-agent
python3 -m pytest -q
```

The root repository is the single Git repository for this monorepo. Generated
reports, traces, runs, and local environment files are ignored.
