# Self-Evolution Architecture

**Tags**: evolution, architecture, memory, launch-readiness

_Created: 2026-05-21_

---

ClawOS should launch with a minimum self-evolution loop already alive.

The loop is:

1. `AutonomousClaw` executes a task through planner, executor, reflector, and metacognition.
2. `Reflector` extracts lessons and personality adjustments.
3. `MetacognitionMonitor` evaluates decision quality and warning signals.
4. `SelfEvolutionEngine` persists the result into `memory/evolution/events.jsonl`.
5. `SelfEvolutionEngine` updates `memory/evolution/policy.json` with open followups and last metrics.
6. `MemoryManager` receives important evolution observations as long-term knowledge.

Design boundary:

- Self-evolution must be traceable before it becomes autonomous.
- Lessons can update memory and policy immediately.
- Source-code self-modification should stay behind explicit approval until tests, rollback, and audit are mature.
- A failed or unimplemented action must never be marked successful.

This is the first launch-ready seed: ClawOS can now remember how it changed, why it changed, and what it should inspect next.
