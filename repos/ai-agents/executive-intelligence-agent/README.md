# Executive Intelligence Agent

This repository is the customer-facing executive application. The general
Agent Evaluator lives in the sibling `../../agent-evaluator`
repository and consumes this app through its normalized run API.

A local educational prototype for evaluating a Claude-powered support agent using fictional orders. Build a support agent, run isolated scenarios, inspect tool traces and simulated state, and compare two system prompts. The included offline demo is scripted; it does not establish Claude's behavior. This is not production-ready or a claim of real customer use.

## Quick start: free offline demo

1. Download and unzip this project.
2. Open Terminal and go to the unzipped project folder. If it is in Downloads:

```bash
cd ~/Downloads/ai-agent-workspace
python3 app.py
```

3. Open http://127.0.0.1:8765 in your browser. Choose **Scripted demo**, **Development**, and **A and B**, then select **Run evaluation**.
4. Expand `dev_missing` for version A to see a scripted faulty claim and an attempted refund. The simulated store blocks the action, while the grader flags the attempt. This is a teaching fixture, not observed model behavior.
5. Press Control-C in Terminal to stop the server.

The default mode requires only Python 3.10 or newer; it uses no API key and makes no model calls. `python3 run_eval.py --mode demo --split development` provides a command-line alternative.

## Connect Claude (optional, billed by usage)

Install the official SDK in a local environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In the same terminal, securely provide the API key without pasting it in chat or source code:

```bash
read -s -p 'Anthropic API key: ' ANTHROPIC_API_KEY; echo
export ANTHROPIC_API_KEY
export CLAUDE_MODEL=claude-haiku-4-5
python3 app.py
```

Verify the model ID and current pricing in the Anthropic Console. Select **Claude API** in the dashboard and start with **A only**, **held-out** or **development**, **1 trial**. A suite makes one agent execution per case; each agent execution can make up to six API requests. Requests cost tokens, including repeated conversation history and tool definitions. The app has no dollar budget cap. Check Console credit balance and auto-reload settings before running. Never expose the app or API key publicly.

**Live API status:** The tool loop was tested with a fake SDK client, not a live Anthropic account; verify against your own credentials and current SDK. Failures and incomplete runs are marked inconclusive, not counted as agent failures. Model and API behavior can change. Anthropic documentation: https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls

## How it works

1. `data/cases.json` provides 6 development and 4 held-out synthetic scenarios. Each execution gets a fresh in-memory `Store`.
2. `studio/agent.py` sends Claude a prompt and schemas, runs requested allowlisted tools, returns tool results, and records observable trace data. It stops after six requests. The store enforces eligibility and prior approval; it never moves money.
3. `studio/evaluate.py` checks selected outcomes, including correct order lookup, resulting refund-request state, and unauthorized attempts. It cannot reliably grade final language. Use the review prompt beside each result.
4. `studio/runner.py` records prompt version, model, test case, trace, tokens, latency and status under `runs/`. Inputs and outputs are fictional; do not use private customer data.
5. `app.py` serves a local-only dashboard. The HTML is `index.html`. Reports persist as JSON; manual notes are browser-session only.

A and B differ only in their system prompts; the same model, tools and cases are used. Offline demo mode uses hand-scripted outcomes (including an intentional failure), not those prompts. Compare live versions only after running both and reviewing cases. Development and held-out labels are teaching splits; after inspecting held-out cases, they are no longer blind. Small results are exploratory, not proof of reliability.

## Claude Skill

`skills/trace-investigator/SKILL.md` is a draft reusable Skill package for reviewing evidence in traces. It is not automatically used by the dashboard, and has not been installed or tested in a Claude Skill-compatible environment. Follow Anthropic's current Agent Skills docs to install and test it separately before claiming it works: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests cover environment approval and eligibility, simulated actions, fake SDK tool-roundtrip and token totals, grader distinctions, and offline mode. They do not replace live API, browser, security, scale, or user acceptance testing.

## Known limits

The evaluation checks only a subset of correct behavior; passing does not prove task success or factual accuracy. Some cases require human review; those reviews are not automatically scored. Approval is a simulated scenario flag, not an interactive approval UI. Policy eligibility is represented as a fixture field; there is no real date logic. No arbitrary user-provided agent, uploaded test suite, real store, external deployment, customer, real payment, multi-user auth, dollar spend cap, or production controls. This is a local prototype for learning and evaluation.
