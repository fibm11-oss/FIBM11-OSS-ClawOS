"""
ClawOS Metacognition Monitor
==============================

元认知监控 —— 我怎么知道自己做得好不好？

监控决策质量，检测异常模式，触发自动干预。

Author: Claw
Version: 2.0.0
"""

import time
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

logger = logging.getLogger("claw.decision.metacognition")


@dataclass
class DecisionRecord:
    """决策记录"""
    timestamp: float
    plan_id: str
    goal: str
    accuracy: float
    efficiency: float
    plan_adherence: float  # 计划偏离度（0=完全偏离，1=完全遵循）
    intervention_needed: bool = False


@dataclass
class MetacognitionReport:
    """元认知报告"""
    decision_quality: float       # 平均准确率
    plan_adherence: float         # 平均计划遵循度
    error_recovery_rate: float    # 错误恢复率
    learning_velocity: float      # 学习速度（最近 vs 早期的准确率差）
    warning_signals: List[str]    # 警告信号
    recommendation: Optional[str]  # 建议


class MetacognitionMonitor:
    """
    元认知监控器。

    跟踪决策历史，评估自身表现，检测异常。
    """

    def __init__(self, max_history: int = 100):
        self.max_history = max_history
        self._history: List[DecisionRecord] = []

    def log_decision(self, record: DecisionRecord):
        """记录一个决策"""
        self._history.append(record)
        if len(self._history) > self.max_history:
            self._history = self._history[-self.max_history:]

    def evaluate_self(self) -> MetacognitionReport:
        """评估自身表现"""
        if len(self._history) < 3:
            return MetacognitionReport(
                decision_quality=0.5,
                plan_adherence=0.5,
                error_recovery_rate=0.0,
                learning_velocity=0.0,
                warning_signals=["数据不足，需要更多决策记录"],
                recommendation="继续执行任务以积累评估数据",
            )

        # 计算各项指标
        recent = self._history[-20:]

        decision_quality = sum(r.accuracy for r in recent) / len(recent)
        plan_adherence = sum(r.plan_adherence for r in recent) / len(recent)

        # 错误恢复率
        failures = [r for r in recent if r.accuracy < 1.0]
        recovered = [r for r in failures if not r.intervention_needed]
        error_recovery_rate = len(recovered) / len(failures) if failures else 1.0

        # 学习速度
        if len(self._history) >= 10:
            early = self._history[:10]
            early_accuracy = sum(r.accuracy for r in early) / len(early)
            learning_velocity = decision_quality - early_accuracy
        else:
            learning_velocity = 0.0

        # 检测警告信号
        warnings = self._detect_warnings(
            decision_quality, plan_adherence, learning_velocity
        )

        # 生成建议
        recommendation = self._generate_recommendation(warnings)

        return MetacognitionReport(
            decision_quality=decision_quality,
            plan_adherence=plan_adherence,
            error_recovery_rate=error_recovery_rate,
            learning_velocity=learning_velocity,
            warning_signals=warnings,
            recommendation=recommendation,
        )

    def _detect_warnings(
        self, quality: float, adherence: float, learning: float
    ) -> List[str]:
        """检测警告信号"""
        warnings = []

        if quality < 0.5:
            warnings.append("决策质量下降（< 50%），可能需要 Context Reset")
        if adherence < 0.6:
            warnings.append("计划偏离度高，可能在边做边想")
        if learning < -0.1:
            warnings.append("学习速度为负，表现持续下降")
        if quality > 0.95:
            warnings.append("准确率极高，可能是任务过于简单")

        return warnings

    def _generate_recommendation(self, warnings: List[str]) -> str:
        """生成建议"""
        if not warnings:
            return "表现正常，继续保持"

        for w in warnings:
            if "Context Reset" in w:
                return "建议执行 Context Reset，刷新上下文"
            if "边做边想" in w:
                return "建议暂停执行，重新进入 THINK 阶段"
            if "持续下降" in w:
                return "建议检查是否有系统性问题（如工具故障、环境变化）"

        return "注意观察，暂不需要干预"

    def get_status(self) -> Dict[str, Any]:
        """状态信息"""
        return {
            "total_decisions": len(self._history),
            "recent_report": self.evaluate_self(),
        }
