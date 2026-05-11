"""
ClawOS Working Memory Monitor (L0)
====================================

监控当前会话的上下文窗口使用率。

不需要存储 —— 这是 LLM 的当前上下文。
但需要监控 —— 利用率过高时触发 Context Reset。

Author: Claw
Version: 2.0.0
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("claw.memory.l0")


class WorkingMemoryMonitor:
    """
    工作记忆监控器 (L0)。

    当前上下文窗口的利用率估算。
    """

    def __init__(self, max_tokens: int = 128000):
        self.max_tokens = max_tokens
        self._estimated_tokens = 0
        self._conversation_turns = 0

    def update(self, turn_tokens: int):
        """更新估算的 token 数"""
        self._estimated_tokens += turn_tokens
        self._conversation_turns += 1

    def check_utilization(self) -> float:
        """估算当前上下文利用率"""
        if self.max_tokens == 0:
            return 0.0
        return self._estimated_tokens / self.max_tokens

    def should_reset(self) -> bool:
        """是否需要 Context Reset"""
        return self.check_utilization() > 0.40

    def should_emergency_compress(self) -> bool:
        """是否需要紧急压缩"""
        return self.check_utilization() > 0.70

    def status(self) -> Dict[str, Any]:
        """状态信息"""
        return {
            "estimated_tokens": self._estimated_tokens,
            "max_tokens": self.max_tokens,
            "utilization": self.check_utilization(),
            "turns": self._conversation_turns,
        }

    def reset(self):
        """重置计数器"""
        self._estimated_tokens = 0
        self._conversation_turns = 0
