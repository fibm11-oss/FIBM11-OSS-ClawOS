"""
ClawOS Self-Evolution Engine
============================

Persistent evolution ledger for turning reflection into durable growth.

This layer deliberately does not rewrite source code on its own. It records
what changed, why it changed, and what should be improved next, so ClawOS can
start life with a traceable self-evolution loop instead of a vague promise.
"""

import json
import time
import logging
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("claw.evolution")


@dataclass
class EvolutionEvent:
    """One durable self-evolution event."""

    timestamp: float
    source: str
    trigger: str
    observation: str
    action: str
    confidence: float
    metrics: Dict[str, Any] = field(default_factory=dict)
    followups: List[str] = field(default_factory=list)


class SelfEvolutionEngine:
    """
    Convert reflections and metacognition reports into persistent state.

    Responsibilities:
    - append an immutable JSONL evolution ledger;
    - maintain a compact policy snapshot for startup context;
    - feed important evolution lessons back into MemoryManager;
    - expose status for operators and tests.
    """

    def __init__(
        self,
        storage_path: str = "./memory/evolution",
        identity: Optional[Any] = None,
        memory: Optional[Any] = None,
        values: Optional[Any] = None,
    ):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.storage_path / "events.jsonl"
        self.policy_path = self.storage_path / "policy.json"
        self.identity = identity
        self.memory = memory
        self.values = values
        self.policy = self._load_policy()

    def _load_policy(self) -> Dict[str, Any]:
        if self.policy_path.exists():
            try:
                return json.loads(self.policy_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("[Evolution] Failed to load policy: %s", exc)

        return {
            "version": 1,
            "mode": "observe_reflect_record",
            "principles": [
                "Never pretend unfinished work succeeded.",
                "Persist lessons before changing strategy.",
                "Prefer reversible changes unless Ouyang explicitly approves risk.",
            ],
            "last_event": None,
            "open_followups": [],
            "metrics": {
                "events_recorded": 0,
                "last_accuracy": None,
                "last_efficiency": None,
            },
        }

    def _save_policy(self) -> None:
        self.policy_path.write_text(
            json.dumps(self.policy, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def record_event(self, event: EvolutionEvent) -> None:
        """Append event and update compact policy snapshot."""
        with open(self.ledger_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")

        metrics = self.policy.setdefault("metrics", {})
        metrics["events_recorded"] = metrics.get("events_recorded", 0) + 1
        metrics["last_accuracy"] = event.metrics.get("accuracy")
        metrics["last_efficiency"] = event.metrics.get("efficiency")
        self.policy["last_event"] = asdict(event)
        self.policy["open_followups"] = self._merge_followups(
            self.policy.get("open_followups", []),
            event.followups,
        )
        self._save_policy()

        logger.info("[Evolution] Recorded event: %s", event.trigger)

    def record_task_reflection(self, plan: Any, reflection: Any, report: Any) -> EvolutionEvent:
        """Create one evolution event from a completed task reflection."""
        followups = self._derive_followups(reflection, report)
        observation = (
            f"Task '{plan.goal}' finished with accuracy={reflection.accuracy:.2f}, "
            f"efficiency={reflection.efficiency:.2f}, lessons={len(reflection.lessons)}."
        )
        action = self._derive_action(reflection, followups)
        confidence = self._derive_confidence(reflection)

        event = EvolutionEvent(
            timestamp=time.time(),
            source="reflector+metacognition",
            trigger=f"task:{plan.goal}",
            observation=observation,
            action=action,
            confidence=confidence,
            metrics={
                "plan_id": reflection.plan_id,
                "accuracy": reflection.accuracy,
                "efficiency": reflection.efficiency,
                "decision_quality": getattr(report, "decision_quality", None),
                "learning_velocity": getattr(report, "learning_velocity", None),
            },
            followups=followups,
        )
        self.record_event(event)
        self._feed_memory(event)
        self._update_identity(plan.goal, reflection)
        return event

    def _derive_followups(self, reflection: Any, report: Any) -> List[str]:
        followups: List[str] = []

        if reflection.accuracy < 1.0:
            followups.append("Inspect failed task actions before declaring the system healthy.")
        if reflection.accuracy < 0.5:
            followups.append("Improve planner decomposition or tool coverage for this task class.")
        if reflection.efficiency < 0.5:
            followups.append("Profile slow task execution and reduce unnecessary steps.")

        for lesson in reflection.lessons:
            if getattr(lesson, "type", "") == "failure_pattern":
                followups.append(f"Prevent repeat failure: {lesson.insight}")

        for warning in getattr(report, "warning_signals", []) or []:
            if warning not in followups:
                followups.append(warning)

        return followups[:10]

    @staticmethod
    def _derive_action(reflection: Any, followups: List[str]) -> str:
        if not followups:
            return "No corrective change required; keep current strategy and retain success patterns."
        if reflection.accuracy < 1.0:
            return "Persist failure lessons and queue followups before attempting riskier autonomy."
        return "Persist observation and monitor for repeated warning signals."

    @staticmethod
    def _derive_confidence(reflection: Any) -> float:
        base = 0.5 + (reflection.accuracy * 0.3) + (reflection.efficiency * 0.2)
        return round(max(0.1, min(0.95, base)), 3)

    @staticmethod
    def _merge_followups(existing: List[str], new_items: List[str]) -> List[str]:
        merged: List[str] = []
        for item in existing + new_items:
            if item and item not in merged:
                merged.append(item)
        return merged[-25:]

    def _feed_memory(self, event: EvolutionEvent) -> None:
        if not self.memory:
            return
        self.memory.remember({
            "content": f"[Evolution] {event.observation} Action: {event.action}",
            "type": "knowledge",
            "importance": 0.7,
            "tags": ["evolution", "reflection"],
            "metadata": {
                "source": event.source,
                "confidence": event.confidence,
                "followups": event.followups,
            },
        })

    def _update_identity(self, goal: str, reflection: Any) -> None:
        if not self.identity or not hasattr(self.identity, "update_capability"):
            return

        skill = self._infer_skill(goal)
        self.identity.update_capability(skill, reflection.accuracy)
        if reflection.accuracy < 1.0 and self.values and hasattr(self.values, "use_value"):
            self.values.use_value("honesty")
            self.values.use_value("growth")

    @staticmethod
    def _infer_skill(goal: str) -> str:
        goal_lower = goal.lower()
        if any(token in goal_lower for token in ("file", "文件", "write", "create", "创建")):
            return "文件操作"
        if any(token in goal_lower for token in ("research", "搜索", "檢索", "研究")):
            return "技术研究"
        if any(token in goal_lower for token in ("code", "implement", "代码", "實作", "实现")):
            return "代码编写"
        return "任务执行"

    def get_evolution_context(self, limit_followups: int = 8) -> str:
        """Compact text suitable for startup or prompt context."""
        lines = ["=== Self-Evolution Policy ==="]
        lines.append(f"mode: {self.policy.get('mode')}")
        lines.append("principles:")
        for principle in self.policy.get("principles", []):
            lines.append(f"- {principle}")

        followups = self.policy.get("open_followups", [])[-limit_followups:]
        if followups:
            lines.append("open_followups:")
            for item in followups:
                lines.append(f"- {item}")
        return "\n".join(lines)

    def status(self) -> Dict[str, Any]:
        metrics = self.policy.get("metrics", {})
        return {
            "storage_path": str(self.storage_path),
            "ledger_exists": self.ledger_path.exists(),
            "events_recorded": metrics.get("events_recorded", 0),
            "open_followups": len(self.policy.get("open_followups", [])),
            "mode": self.policy.get("mode"),
            "last_accuracy": metrics.get("last_accuracy"),
            "last_efficiency": metrics.get("last_efficiency"),
        }
