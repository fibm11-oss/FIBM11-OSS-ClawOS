"""
ClawOS Memory Manager
=====================

四层记忆的统一入口。

Author: Claw
Version: 2.0.0
"""

import time
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
from dataclasses import dataclass, field

from .working import WorkingMemoryMonitor
from .episodic import EpisodicMemory, EpisodeRecord
from .semantic import SemanticMemory
from .core import CoreMemory
from .context_reset import ContextResetManager
from .forgetting import ForgettingProtocol

logger = logging.getLogger("claw.memory")


@dataclass
class RememberDecision:
    """记忆决策"""
    remember: bool
    level: str  # "L1", "L2", "L3"
    importance: float = 0.5
    reason: str = ""


@dataclass
class MemoryItem:
    """记忆条目"""
    id: str
    content: str
    level: str
    importance: float
    timestamp: float
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class MemoryManager:
    """
    四层记忆统一管理。

    提供记住、回忆、遗忘、整理四个核心操作。
    """

    def __init__(self, storage_path: str = "./memory"):
        self.storage_path = Path(storage_path)

        # 初始化四层记忆
        self.l0 = WorkingMemoryMonitor()
        self.l1 = EpisodicMemory(
            storage_path=str(self.storage_path / "episodes")
        )
        self.l2 = SemanticMemory(
            storage_path=str(self.storage_path / "knowledge")
        )
        self.l3 = CoreMemory(
            storage_path=str(self.storage_path / "core" / "MEMORY.md")
        )

        # 辅助模块
        self.context_reset = ContextResetManager(
            l0=self.l0, l1=self.l1
        )
        self.forgetting = ForgettingProtocol(
            l1=self.l1, l2=self.l2, l3=self.l3
        )

        logger.info("[Memory] 四层记忆系统初始化完成")

    # ── 核心 API ──

    def remember(self, event: Dict[str, Any]) -> RememberDecision:
        """
        记住一件事。

        自动判断应该存入哪一层。
        """
        decision = self._should_remember(event)

        if not decision.remember:
            logger.debug(f"[Memory] 不值得记: {event.get('content', '')[:50]}")
            return decision

        if decision.level == "L1":
            self.l1.record(
                content=event.get("content", ""),
                event_type=event.get("type", "note"),
                importance=decision.importance,
                tags=event.get("tags", []),
                metadata=event.get("metadata", {}),
            )
        elif decision.level == "L2":
            self.l2.store(
                title=event.get("title", f"note_{int(time.time())}"),
                content=event.get("content", ""),
                tags=event.get("tags", []),
            )
        elif decision.level == "L3":
            self.l3.update(event.get("content", ""))

        logger.info(
            f"[Memory] 已记住 [{decision.level}] "
            f"importance={decision.importance:.2f}: "
            f"{event.get('content', '')[:50]}..."
        )
        return decision

    def recall(self, query: str, level: str = "auto", limit: int = 10) -> List[MemoryItem]:
        """
        回忆相关的事。

        level: "auto" | "L1" | "L2" | "L3" | "all"
        """
        results = []

        if level in ("auto", "L1", "all"):
            l1_results = self.l1.search(query, limit=limit)
            for r in l1_results:
                results.append(MemoryItem(
                    id=r.id, content=r.content, level="L1",
                    importance=r.importance, timestamp=r.timestamp,
                    tags=r.tags,
                ))

        if level in ("auto", "L2", "all"):
            l2_results = self.l2.search(query, limit=limit)
            for r in l2_results:
                results.append(MemoryItem(
                    id=r.get("path", ""), content=r.get("content", ""),
                    level="L2", importance=0.7, timestamp=0,
                    tags=r.get("tags", []),
                ))

        if level in ("L3", "all"):
            l3_content = self.l3.read()
            if query.lower() in l3_content.lower():
                results.append(MemoryItem(
                    id="CORE", content=l3_content, level="L3",
                    importance=1.0, timestamp=time.time(),
                ))

        # 按重要性排序
        results.sort(key=lambda x: x.importance, reverse=True)
        return results[:limit]

    def forget(self, criteria: Optional[Dict] = None) -> int:
        """主动遗忘"""
        return self.forgetting.cleanup(criteria)

    def consolidate(self) -> Dict[str, Any]:
        """整理记忆（提炼、迁移、清理）"""
        report = {
            "l1_expired": 0,
            "l1_promoted": 0,
            "l2_expired": 0,
            "l3_consolidated": False,
        }

        # L1 → L2 提炼
        promoted = self.forgetting.promote_l1_to_l2()
        report["l1_promoted"] = promoted

        # L1 过期清理
        expired = self.forgetting.expire_old_l1()
        report["l1_expired"] = expired

        # L2 孤立清理
        report["l2_expired"] = self.forgetting.expire_orphan_l2()

        # L3 精简
        report["l3_consolidated"] = self.forgetting.consolidate_l3()

        logger.info(f"[Memory] 整理完成: {report}")
        return report

    def get_context_summary(self, max_tokens: int = 2000) -> str:
        """
        获取当前上下文摘要（供 LLM 使用）。

        组合 L3 + 最近的 L1 记录，形成精简的上下文。
        """
        parts = []

        # L3 核心记忆
        core = self.l3.read()
        if core:
            parts.append("=== 核心记忆 ===\n" + core)

        # L1 最近记录（最多 5 条）
        recent = self.l1.get_recent(limit=5)
        if recent:
            parts.append("\n=== 最近事件 ===")
            for ep in recent:
                parts.append(f"- [{ep.event_type}] {ep.content[:100]}")

        summary = "\n".join(parts)

        # 粗略截断（按字符数估算 token）
        if len(summary) > max_tokens * 2:
            summary = summary[:max_tokens * 2] + "\n...(已截断)"

        return summary

    def status(self) -> Dict[str, Any]:
        """记忆系统健康状态"""
        return {
            "l0": self.l0.status(),
            "l1": self.l1.status(),
            "l2": self.l2.status(),
            "l3": self.l3.status(),
        }

    # ── 内部方法 ──

    def _should_remember(self, event: Dict[str, Any]) -> RememberDecision:
        """判断事件是否值得记住"""
        score = 0.0
        content = event.get("content", "").lower()
        event_type = event.get("type", "note")
        tags = event.get("tags", [])

        # 用户相关
        if event_type == "user_instruction":
            score += 0.4
        if event_type == "user_correction":
            score += 0.5  # 纠正最值得记
        if "preference" in tags or "偏好" in content:
            score += 0.4

        # 任务相关
        if event_type == "task_completion":
            score += 0.3
        if event_type == "task_failure":
            score += 0.4
        if "error" in tags or "lesson" in tags:
            score += 0.3

        # 知识相关
        if event_type == "knowledge":
            score += 0.4
        if "design" in tags or "架构" in content:
            score += 0.3

        # 系统/测试事件给基础分
        if event_type == "system_event":
            score += 0.2
        if "test" in tags:
            score += 0.2

        # 去重检查
        if self._already_knows(event.get("content", "")):
            score -= 0.3

        # 确定层级
        if score >= 0.7:
            level = "L2"
        elif score >= 0.3:
            level = "L1"
        else:
            return RememberDecision(remember=False, level="L1", importance=score, reason=f"score={score:.2f} too low")

        return RememberDecision(
            remember=True,
            level=level,
            importance=min(score, 1.0),
            reason=f"score={score:.2f}, type={event_type}"
        )

    def _already_knows(self, content: str) -> bool:
        """检查是否已经知道（简单去重）"""
        if not content:
            return False
        # 检查 L1 最近 10 条
        recent = self.l1.get_recent(limit=10)
        for ep in recent:
            if self._similarity(content, ep.content) > 0.8:
                return True
        return False

    @staticmethod
    def _similarity(a: str, b: str) -> float:
        """简单的字符串相似度（共同字符比例）"""
        if not a or not b:
            return 0.0
        common = set(a) & set(b)
        return len(common) / max(len(set(a)), len(set(b)))

    def __repr__(self) -> str:
        return f"MemoryManager(l1={self.l1.status()['total_records']}, l2={self.l2.status()['total_files']})"
