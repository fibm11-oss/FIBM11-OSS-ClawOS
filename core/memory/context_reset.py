"""
ClawOS Context Reset Manager
==============================

上下文窗口利用率过高时，自动触发重置。

参考 Agent Harness 报告：上下文利用率 > 40% 断崖式下跌。
Context Reset 比压缩更有效。

Author: Claw
Version: 2.0.0
"""

import logging
from typing import Optional
from dataclasses import dataclass

logger = logging.getLogger("claw.memory.reset")


@dataclass
class ResetAction:
    """重置动作"""
    type: str  # "none", "soft", "hard"
    summary: str = ""


class ContextResetManager:
    """
    Context Reset 管理器。

    监控 L0 利用率，在阈值触发时执行重置策略。
    """

    def __init__(self, l0, l1, threshold_high: float = 0.40,
                 threshold_critical: float = 0.70):
        self.l0 = l0
        self.l1 = l1
        self.threshold_high = threshold_high
        self.threshold_critical = threshold_critical

    def evaluate(self) -> ResetAction:
        """评估是否需要 Context Reset"""
        utilization = self.l0.check_utilization()

        if utilization < self.threshold_high:
            return ResetAction(type="none")

        if utilization < self.threshold_critical:
            # SOFT RESET
            recent = self.l1.get_recent(limit=10)
            summary_parts = []
            for ep in recent[-5:]:
                summary_parts.append(f"- [{ep.event_type}] {ep.content[:100]}")

            summary = "上下文摘要（Context Reset 生成）：\n" + "\n".join(summary_parts)
            logger.info(f"[Reset] SOFT RESET (利用率 {utilization:.1%})")

            # 将清除的对话写入 L1
            self.l1.record(
                content=f"Context Reset (soft): 利用率 {utilization:.1%}",
                event_type="system_event",
                importance=0.5,
                tags=["context_reset", "soft"],
            )

            self.l0.reset()
            return ResetAction(type="soft", summary=summary)

        # HARD RESET
        logger.warning(f"[Reset] HARD RESET (利用率 {utilization:.1%})")
        self.l1.record(
            content=f"Context Reset (hard): 利用率 {utilization:.1%}",
            event_type="system_event",
            importance=0.7,
            tags=["context_reset", "hard"],
        )

        summary = "紧急 Context Reset：仅保留当前任务状态。"
        self.l0.reset()
        return ResetAction(type="hard", summary=summary)
