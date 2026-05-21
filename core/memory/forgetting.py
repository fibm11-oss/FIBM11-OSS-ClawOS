"""
ClawOS Forgetting Protocol
===========================

主动遗忘协议 —— 遗忘是特性，不是缺陷。

Author: Claw
Version: 2.1.0
"""

import json
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

logger = logging.getLogger("claw.memory.forgetting")


class ForgettingProtocol:
    """
    遗忘协议 v3.0。

    主动管理记忆生命周期：
    - L1: 7 天后清理低重要性记录，高重要性提炼到 L2
    - L2: 30 天未被检索的孤立条目清理
    - L3: 保持在合理大小（100 条以内）

    v3.0 新增：遗忘→ReplayBuffer 闭环
    - 低重要性 (<0.6) 的 L1 记录先写入 ReplayBuffer 再删除
    - 被遗忘的经验变成训练信号
    """

    def __init__(self, l1, l2, l3, replay_buffer=None):
        self.l1 = l1
        self.l2 = l2
        self.l3 = l3
        self.replay_buffer = replay_buffer  # v3.0：可选 ReplayBuffer 注入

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
        """
        清理 L1 中过期且低重要性的记录。

        扫描所有 JSONL 文件：
        - 超过 max_age_days 天的文件：逐条检查
        - importance < min_importance: 删除（遗忘）
        - importance >= min_importance: 提炼到 L2 后删除
        - 空文件：删除

        Args:
            max_age_days: 最大保留天数
            min_importance: 重要性阈值，低于此值的记录被遗忘

        Returns:
            int: 被清理的记录数
        """
        now = time.time()
        cutoff_time = now - (max_age_days * 86400)
        cutoff_date = datetime.fromtimestamp(cutoff_time).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")

        expired_records = 0
        promoted_count = 0

        # 扫描 episodes 目录下的所有 JSONL 文件
        storage_path = getattr(self.l1, 'storage_path', None)
        if not storage_path:
            logger.warning("[Forget] L1 storage_path not found, skipping expire")
            return 0

        jsonl_files = sorted(storage_path.glob("*.jsonl"))

        for file_path in jsonl_files:
            # 从文件名提取日期
            file_date = file_path.stem  # e.g., "2026-05-20"

            # 跳过今天的文件
            if file_date >= today:
                continue

            # 只处理超过 max_age_days 的文件
            if file_date > cutoff_date:
                continue

            logger.info(f"[Forget] Processing expired file: {file_path.name}")

            try:
                records = []
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue

                if not records:
                    # 空文件，直接删除
                    file_path.unlink()
                    logger.info(f"[Forget] Deleted empty file: {file_path.name}")
                    continue

                # 分类处理每条记录
                kept_records = []
                for record_data in records:
                    importance = record_data.get("importance", 0.5)

                    if importance >= min_importance:
                        # 高重要性 → 提炼到 L2
                        content = record_data.get("content", "")
                        title = f"{record_data.get('event_type', 'note')}_{record_data.get('id', 'unknown')}"

                        # 检查 L2 是否已有类似内容
                        existing = self.l2.search(content[:50], limit=1)
                        if not existing:
                            self.l2.store(
                                title=title,
                                content=content,
                                tags=record_data.get("tags", []) + ["promoted_from_l1"],
                            )
                            promoted_count += 1

                        # 高重要性记录也保留在 L1（标记以便追踪）
                        kept_records.append(record_data)
                    else:
                        # 低重要性 → 遗忘
                        # v3.0：先写入 ReplayBuffer 作为训练信号
                        if self.replay_buffer:
                            try:
                                rep_content = record_data.get("content", "")
                                self.replay_buffer.add(
                                    observation={"context": rep_content[:200], "importance": importance},
                                    action={"type": "memorized", "action": record_data.get("event_type", "note")},
                                    reward=importance * 0.5,  # 低重要性=低奖励
                                    next_observation={"forgotten": True},
                                    done=True,
                                    episode_id=record_data.get("id", "unknown"),
                                    memory_id=record_data.get("id", "unknown"),
                                    skill_tag=record_data.get("skill_tag", "memory"),
                                    importance=importance,
                                    learning_value=max(0.1, 1.0 - importance),  # 低重要性=高学习价值
                                )
                                logger.debug(f"[Forget] → ReplayBuffer: {record_data.get('id', '?')}")
                            except Exception as ex:
                                logger.debug(f"[Forget] ReplayBuffer write skipped: {ex}")
                        expired_records += 1

                if kept_records:
                    # 重写文件，只保留高重要性记录
                    with open(file_path, 'w', encoding='utf-8') as f:
                        for record_data in kept_records:
                            f.write(json.dumps(record_data, ensure_ascii=False) + '\n')
                else:
                    # 全部清理，删除文件
                    file_path.unlink()
                    logger.info(f"[Forget] Deleted fully cleaned file: {file_path.name}")

            except (IOError, OSError) as e:
                logger.error(f"[Forget] Error processing {file_path.name}: {e}")

        logger.info(
            f"[Forget] L1 expire complete: "
            f"{expired_records} forgotten, {promoted_count} promoted to L2"
        )
        return expired_records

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

    def consolidate_l3(self, max_sections: int = 50) -> bool:
        """
        精简 L3 核心记忆。

        保持核心记忆在合理大小：
        - 解析 ## 章节
        - 按内容长度排序（更长的章节通常更重要）
        - 保留前 max_sections 个最丰富的章节
        - 保留文件头部（在第一个 ## 之前的内容）

        Args:
            max_sections: 最大保留章节数

        Returns:
            bool: True if consolidation was performed
        """
        content = self.l3.read()
        if not content:
            return False

        lines = content.split("\n")

        # 快速估算：如果总行数在合理范围内，跳过
        if len(lines) <= max_sections * 10:
            return False

        # 解析为章节
        header_lines = content.split("## ")
        if len(header_lines) <= max_sections + 1:
            return False

        logger.info(f"[Forget] L3 需要精简: {len(header_lines)} 章节 → 目标 {max_sections}")

        # 第一个元素是文件头部（在第一个 ## 之前），必须保留
        preamble = header_lines[0].rstrip()

        # 收集所有章节
        sections: List[Dict[str, Any]] = []
        for i, section_text in enumerate(header_lines[1:], 1):
            section_title = section_text.split("\n")[0].strip()
            section_content = "\n".join(section_text.split("\n"))
            section_length = len(section_content)
            sections.append({
                "index": i,
                "title": section_title,
                "content": section_content,
                "length": section_length,
            })

        # 按内容长度排序（更长的章节更可能包含重要信息）
        sections.sort(key=lambda s: s["length"], reverse=True)

        # 保留前 max_sections 个最丰富的章节
        kept_sections = sections[:max_sections]

        # 按原始顺序重新排列
        kept_sections.sort(key=lambda s: s["index"])

        # 重新组装
        new_content = preamble + "\n\n"
        for section in kept_sections:
            new_content += "## " + section["content"] + "\n"

        # 写入精简后的记忆
        self.l3.update(new_content.strip())
        logger.info(
            f"[Forget] L3 精简完成: "
            f"{len(sections)} → {len(kept_sections)} 章节 "
            f"({len(new_content)} chars)"
        )
        return True

    def status(self) -> Dict[str, Any]:
        """遗忘协议状态"""
        return {
            "l1_storage": str(getattr(self.l1, 'storage_path', 'N/A')),
            "l2_file_count": len(self.l2.list_all()) if hasattr(self.l2, 'list_all') else 0,
            "l3_size": (
                len(self.l3.read()) if hasattr(self.l3, 'read') else 0
            ),
        }
