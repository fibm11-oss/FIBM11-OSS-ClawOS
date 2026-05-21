# Tool Use Bootstrap

Use this skill when ClawOS is uncertain whether it can use tools, terminal commands, web search, or local skills.

Workflow:

1. Read the capability bootstrap report from `memory/capabilities.json`.
2. Inspect the unified tool registry before claiming a capability is impossible.
3. Prefer verified Zone A tools for low-risk work.
4. Treat `web_search` and `web_fetch` as available external information tools when registered.
5. Treat `shell_exec` as terminal capability, but remember it is Zone C and requires explicit authorization.
6. Never say a tool was used unless an execution result exists.
7. If a tool fails, record the exact failure and adjust the plan instead of pretending success.
