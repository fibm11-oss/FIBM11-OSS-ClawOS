"""
ClawOS Episodic Memory (L1)
============================

即时记忆 —— 最近的交互和事件记录。

存储格式：JSONL（每行一条）
生命周期：7 天（重要记录提炼到 L2）

Author: Claw
Version: 2.0.0
"""

import json
import time
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
from collections import deque

logger = logging.getLogger("claw.memory.l1")


@dataclass
class EpisodeRecord:
    """即时记忆记录"""
    id: str
    content: str
    event_type: str  # interaction, task_result, error, note, user_instruction
    importance: float  # 0.0 - 1.0
    timestamp: float
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "content": self.content,
            "event_type": self.event_type,
            "importance": self.importance,
            "timestamp": self.timestamp,
            "tags": self.tags,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'EpisodeRecord':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class EpisodicMemory:
    """
    即时记忆 (L1)。

    记录最近的交互和事件，支持按时间回溯和关键词搜索。
    """

    def __init__(self, storage_path: str = "./memory/episodes"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._cache: deque = deque(maxlen=200)  # 内存缓存最近 200 条
        self._today_file = self._get_today_file()
        self._load_today()

    def _get_today_file(self) -> Path:
        """获取今天的记录文件"""
        today = datetime.now().strftime("%Y-%m-%d")
        return self.storage_path / f"{today}.jsonl"

    def _load_today(self):
        """加载今天的记录到缓存"""
        if self._today_file.exists():
            try:
                with open(self._today_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            try:
                                record = EpisodeRecord.from_dict(json.loads(line))
                                self._cache.append(record)
                            except json.JSONDecodeError:
                                continue
            except IOError as e:
                logger.error(f"[L1] 加载今日记录失败: {e}")

    def record(
        self,
        content: str,
        event_type: str = "note",
        importance: float = 0.5,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None,
    ) -> EpisodeRecord:
        """记录一条即时记忆"""
        record = EpisodeRecord(
            id=f"ep_{int(time.time() * 1000)}",
            content=content,
            event_type=event_type,
            importance=importance,
            timestamp=time.time(),
            tags=tags or [],
            metadata=metadata or {},
        )

        # 写入文件
        try:
            with open(self._today_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record.to_dict(), ensure_ascii=False) + '\n')
        except IOError as e:
            logger.error(f"[L1] 写入失败: {e}")

        # 更新缓存
        self._cache.append(record)
        return record

    def search(self, query: str, limit: int = 10) -> List[EpisodeRecord]:
        """关键词搜索"""
        query_lower = query.lower()
        results = []
        for record in reversed(self._cache):
            if query_lower in record.content.lower() or \
               query_lower in " ".join(record.tags).lower():
                results.append(record)
                if len(results) >= limit:
                    break
        return results

    def get_recent(self, limit: int = 10) -> List[EpisodeRecord]:
        """获取最近的记录"""
        return list(self._cache)[-limit:]

    def get_by_importance(self, min_importance: float = 0.5) -> List[EpisodeRecord]:
        """获取高重要性的记录"""
        return [r for r in self._cache if r.importance >= min_importance]

    def get_by_date(self, date_str: str) -> List[EpisodeRecord]:
        """获取指定日期的记录"""
        target_file = self.storage_path / f"{date_str}.jsonl"
        records = []
        if target_file.exists():
            try:
                with open(target_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            try:
                                records.append(EpisodeRecord.from_dict(json.loads(line)))
                            except json.JSONDecodeError:
                                continue
            except IOError:
                pass
        return records

    def delete_record(self, record_id: str) -> bool:
        """删除指定记录"""
        if not self._today_file.exists():
            return False
        try:
            with open(self._today_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            with open(self._today_file, 'w', encoding='utf-8') as f:
                for line in lines:
                    if record_id not in line:
                        f.write(line)
            # 更新缓存
            self._cache = deque(
                [r for r in self._cache if r.id != record_id],
                maxlen=200
            )
            return True
        except IOError:
            return False

    def count_by_type(self) -> Dict[str, int]:
        """按类型统计记录数"""
        counts = {}
        for record in self._cache:
            counts[record.event_type] = counts.get(record.event_type, 0) + 1
        return counts

    def status(self) -> Dict[str, Any]:
        """状态信息"""
        return {
            "cached_records": len(self._cache),
            "today_file": str(self._today_file),
            "by_type": self.count_by_type(),
            "total_records": len(self._cache),  # 近似值
        }
