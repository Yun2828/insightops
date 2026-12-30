# Read the project in this order

1. Run the offline demo. In `dev_missing`, compare A and B. Why does A fail even though the simulated store blocks its attempted action? What would a human need to verify in its answer?
2. Read `data/cases.json`. Identify inputs, starting state, expected state, split, and manual review prompt. Think about cases where the rubric misses a failure.
3. Read `studio/store.py`. Find the tool schemas and observe how `Store.call` enforces state and approval independently of the model.
4. Read `studio/agent.py`. Follow messages, the Claude response, each `tool_use` block, the matching `tool_result`, token counts, and loop limit. Compare this with `demo` and note that demo fixtures are scripted.
5. Read `studio/evaluate.py`. Add a meaningful new check without assuming that one exact tool order is always necessary.
6. Read `studio/runner.py` and `index.html` to understand report persistence and presentation.
7. Connect Claude only after checking billing. Start with one version and a small split. Record observed failures before changing one variable. Do not attribute synthetic demo results to Claude.
8. Read `skills/trace-investigator/SKILL.md`; run it only in a supported Skill environment. The dashboard does not invoke it.

Suggested extension: add a test where a lookup request uses the wrong order ID and verify that the grader catches it. Then improve how the final answer is manually reviewed.
