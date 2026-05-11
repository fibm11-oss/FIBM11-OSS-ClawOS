"""
ClawOS Forgetting Protocol
===========================

主动遗忘协议 —— 遗忘是特性，不是缺陷。

Author: Claw
Version: 2.0.0
"""

import time
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("claw.memory.forgetting")


class ForgettingProtocol:
    """
    遗忘协议。

    主动管理记忆生命周期：
    - L1: 7 天后清理低重要性记录，高重要性提炼到 L2
    - L2: 30 天未被检索的孤立条目清理
    - L3: 保持在合理大小（100 条以内）
    """

    def __init__(self, l1, l2, l3):
        self.l1 = l1
        self.l2 = l2
        self.l3 = l3

    def cleanup(self, criteria: Optional[Dict] = None) -> int:
        """执行清理（返回删除的记录数）"""
        total = 0

        # L1 过期清理
        total += self.expire_old_l1()

        # L2 孤立清理
        total += self.expire_orphan_l2()

        return total

    def promote_l1_to_l2(self) -> int:
        """
        将 L1 高重要性记录提炼到 L2。

        Returns:
            提炼的记录数
        """
        promoted = 0
        high_importance = self.l1.get_by_importance(min_importance=0.6)

        for record in high_importance:
            # 检查是否已经存在类似内容
            existing = self.l2.search(record.content[:50], limit=1)
            if existing:
                continue  # 已有类似内容

            # 提炼到 L2
            title = f"{record.event_type}_{record.id}"
            self.l2.store(
                title=title,
                content=record.content,
                tags=record.tags + ["promoted_from_l1"],
            )
            promoted += 1
            logger.info(f"[Forget] L1→L2 提炼: {record.id}")

        return promoted

    def expire_old_l1(self, max_age_days: int = 7,
                      min_importance: float = 0.5) -> int:
        """清理 L1 中过期且低重要性的记录"""
        now = time.time()
        max_age_seconds = max_age_days * 86400
        expired = 0

        # 注意：当前 L1 只缓存当天记录
        # 真正的过期清理需要检查历史文件
        # 这里简化为只处理缓存中的旧记录
        # TODO: 实现跨日文件清理

        return expired

    def expire_orphan_l2(self, max_age_days: int = 30,
                         min_access_count: int = 0) -> int:
        """清理 L2 中从未被检索的孤立条目"""
        deleted = 0
        files = self.l2.list_all()

        for f in files:
            if f["access_count"] <= min_access_count:
                if self.l2.delete(f["filename"]):
                    deleted += 1
                    logger.info(f"[Forget] L2 孤立清理: {f['filename']}")

        return deleted

    def consolidate_l3(self, max_items: int = 100) -> bool:
        """精简 L3 核心记忆"""
        content = self.l3.read()
        if not content:
            return False

        lines = content.split("\n")
        if len(lines) <= max_items * 5:  # 粗略估算
            return False

        # TODO: 实现智能精简（提取最关键的章节）
        logger.info("[Forget] L3 需要精简（当前过大）")
        return False
