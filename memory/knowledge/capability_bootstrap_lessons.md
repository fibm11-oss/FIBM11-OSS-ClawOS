# Capability Bootstrap Lessons

**Tags**: tools, skills, capability, agent-architecture

_Created: 2026-05-21_

---

Ouyang's experience from designing multiple agent architectures:

At the beginning, an agent may think it is only a language model. It may believe it cannot call tools, search the web, use a terminal, or use skills, even when those abilities are described in the system prompt. Pure prompt setting is not reliable enough.

Engineering conclusion:

- Capability identity must be grounded in runtime state, not only personality text.
- Tool availability should be declared through a registry and verified with safe probes.
- The agent should receive a compact capability report at startup.
- Skills should be discoverable as local `SKILL.md` procedures.
- Web and terminal capabilities should be explicit, including permission boundaries.
- Failed or unimplemented tools must return failure, not "placeholder success".

ClawOS response:

- `SkillRegistry` discovers durable local skills.
- `CapabilityBootstrap` records declared tools, verified safe probes, terminal boundaries, web availability, and skill discovery.
- `memory/capabilities.json` persists this self-knowledge.
- `AutonomousClaw.get_agent_context()` exposes capabilities and skills to future LLM-backed turns.

This turns "you have tools" from a fragile instruction into inspectable self-knowledge.
