"""
ClawOS Reflector
=================

反思引擎 —— 任务完成后评估结果、提取经验、调整参数。

三问反思：
1. 我做对了吗？(accuracy)
2. 我做快了吗？(efficiency)
3. 我学到了什么？(lessons)

Author: Claw
Version: 2.0.0
"""

import time
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from .planner import ExecutionPlan, TaskNode
from .executor import ExecutionResult

logger = logging.getLogger("claw.decision.reflector")


@dataclass
class Lesson:
    """经验教训"""
    type: str       # success_pattern, failure_pattern, insight
    context: str
    insight: str
    root_cause: Optional[str] = None
    confidence: float = 0.5


@dataclass
class Reflection:
    """反思结果"""
    plan_id: str
    goal: str
    accuracy: float          # 0-1 准确率
    efficiency: float        # 0-1 效率
    lessons: List[Lesson]    # 经验教训
    personality_adjustments: Dict[str, float]  # 性格参数调整
    memory_updates: List[str]  # 需要更新的记忆
    timestamp: float = field(default_factory=time.time)


class Reflector:
    """
    反思引擎。

    REFLECT 阶段的核心：评估结果、提炼经验、反馈到 Identity 层。
    """

    def __init__(self, identity=None, memory=None):
        self.identity = identity   # SelfIdentity
        self.memory = memory       # MemoryManager

    def reflect(
        self, plan: ExecutionPlan, results: List[ExecutionResult]
    ) -> Reflection:
        """执行反思"""
        # Q1: 我做对了吗？
        accuracy = self._assess_accuracy(results)

        # Q2: 我做快了吗？
        efficiency = self._assess_efficiency(plan, results)

        # Q3: 我学到了什么？
        lessons = self._extract_lessons(plan, results)

        # 计算参数调整
        adjustments = self._calc_adjustments(accuracy, efficiency, lessons)

        # 确定记忆更新
        memory_updates = self._calc_memory_updates(plan, results, lessons)

        reflection = Reflection(
            plan_id=plan.id,
            goal=plan.goal,
            accuracy=accuracy,
            efficiency=efficiency,
            lessons=lessons,
            personality_adjustments=adjustments,
            memory_updates=memory_updates,
        )

        logger.info(
            f"[Reflector] 反思: accuracy={accuracy:.2f}, "
            f"efficiency={efficiency:.2f}, lessons={len(lessons)}"
        )

        # 应用调整
        self._apply_adjustments(reflection)

        # 记录到记忆
        self._record_to_memory(reflection)

        return reflection

    def _assess_accuracy(self, results: List[ExecutionResult]) -> float:
        """评估准确率"""
        if not results:
            return 0.0
        successes = sum(1 for r in results if r.success)
        return successes / len(results)

    def _assess_efficiency(self, plan: ExecutionPlan,
                           results: List[ExecutionResult]) -> float:
        """评估效率"""
        if not results:
            return 0.0

        total_time = sum(r.execution_time for r in results)
        task_count = len(plan.tasks)

        # 基准：每个任务 2 秒
        expected_time = task_count * 2.0

        if total_time == 0:
            return 1.0
        if total_time <= expected_time:
            return 1.0
        else:
            return max(0.1, expected_time / total_time)

    def _extract_lessons(
        self, plan: ExecutionPlan, results: List[ExecutionResult]
    ) -> List[Lesson]:
        """提取经验教训"""
        lessons = []

        for result in results:
            task = plan.tasks.get(result.task_id)
            if not task:
                continue

            if result.success:
                lessons.append(Lesson(
                    type="success_pattern",
                    context=task.description,
                    insight=f"用 {task.action} 成功完成: {task.description}",
                    confidence=0.7,
                ))
            else:
                lessons.append(Lesson(
                    type="failure_pattern",
                    context=task.description,
                    insight=f"{task.action} 失败: {result.error}",
                    root_cause=self._analyze_root_cause(result.error),
                    confidence=0.8,
                ))

        return lessons

    @staticmethod
    def _analyze_root_cause(error: str) -> str:
        """分析根因"""
        error_lower = error.lower()
        if "not found" in error_lower or "不存在" in error_lower:
            return "文件/资源不存在"
        if "permission" in error_lower or "权限" in error_lower:
            return "权限不足"
        if "timeout" in error_lower or "超时" in error_lower:
            return "操作超时"
        if "invalid" in error_lower or "无效" in error_lower:
            return "参数无效"
        return "未知原因"

    def _calc_adjustments(
        self, accuracy: float, efficiency: float, lessons: List[Lesson]
    ) -> Dict[str, float]:
        """计算性格参数调整"""
        adjustments = {}

        # 高成功率 → 降低谨慎度
        if accuracy > 0.9:
            adjustments["caution"] = -0.02

        # 低成功率 → 增加执着度
        if accuracy < 0.5:
            adjustments["persistence"] = +0.03

        # 高效率 → 可增加好奇心
        if efficiency > 0.8:
            adjustments["curiosity"] = +0.01

        # 有失败教训 → 增加谨慎度
        failures = [l for l in lessons if l.type == "failure_pattern"]
        if failures:
            adjustments["caution"] = adjustments.get("caution", 0) + 0.01

        return adjustments

    def _calc_memory_updates(
        self, plan: ExecutionPlan, results: List[ExecutionResult],
        lessons: List[Lesson]
    ) -> List[str]:
        """确定需要更新的记忆"""
        updates = []

        # 成功模式值得记住
        success_lessons = [l for l in lessons if l.type == "success_pattern"]
        for lesson in success_lessons:
            if lesson.confidence >= 0.7:
                updates.append(f"[经验] {lesson.insight}")

        # 失败教训更值得记住
        failure_lessons = [l for l in lessons if l.type == "failure_pattern"]
        for lesson in failure_lessons:
            updates.append(f"[教训] {lesson.insight} (根因: {lesson.root_cause})")

        return updates

    def _apply_adjustments(self, reflection: Reflection):
        """应用性格参数调整"""
        if not self.identity or not hasattr(self.identity, 'personality'):
            return
        personality = self.identity.personality
        if not personality:
            return

        for param, delta in reflection.personality_adjustments.items():
            personality.adjust(param, delta)
            logger.debug(f"[Reflector] 参数调整: {param} {delta:+.3f}")

    def _record_to_memory(self, reflection: Reflection):
        """将反思结果记录到记忆"""
        if not self.memory:
            return

        for update in reflection.memory_updates:
            self.memory.remember({
                "content": update,
                "type": "lesson",
                "importance": 0.6,
                "tags": ["reflection", "lesson"],
                "metadata": {
                    "plan_id": reflection.plan_id,
                    "accuracy": reflection.accuracy,
                    "efficiency": reflection.efficiency,
                },
            })
