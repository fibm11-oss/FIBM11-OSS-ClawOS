"""
ClawOS Replay Buffer (Q1V2 Integration) v3.0
=============================================

用於學習的經驗重放緩衝區。從低重要性記憶中收集訓練數據。

設計特性（基於 Q1Agent v2）：
- 固定大小的環形緩衝區，優先級排序
- 按照重要性/學習價值過濾記憶
- 支持批量取樣以進行小批量訓練
- 與遺忘協議集成（低重要性 L1 → ReplayBuffer）
- 支持經驗權重/優先級取樣（PER）
- 內存狀態持久化

v3.0 改進：
- 與 Q6RhythmEngine 耦合以進行時間感知取樣
- 支持技能特定的子緩衝區
- 集成能量感知取樣（高能量時優先探索）
- 追蹤樣本年齡和 n_views

Author: Claw
Version: 3.0.0
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
from collections import deque
import random

logger = logging.getLogger("claw.memory.replay_buffer")

# ============================================================================
# Data Structures
# ============================================================================

@dataclass
class ExperienceSample:
    """表示單個經驗樣本以進行重放。"""
    
    sample_id: str                          # 唯一標識符
    episode_id: str                         # 源記憶所屬的情節
    memory_id: str                          # 原始記憶 ID
    
    # 經驗內容
    observation: Dict[str, Any]             # 感知狀態（上下文、目標等）
    action: Dict[str, Any]                  # 採取的行動（決策、工具呼叫等）
    reward: float                           # 獲得的獎勵（0-1）
    next_observation: Dict[str, Any]        # 後續狀態
    done: bool                              # 情節是否結束
    
    # 元數據
    skill_tag: str                          # 相關技能（"coding"、"reasoning" 等）
    importance: float                       # 原始重要性（0-1）
    learning_value: float                   # 學習價值估計（0-1）
    priority_weight: float = 1.0            # PER 優先級權重
    
    # 生命週期
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_sampled_at: Optional[str] = None
    n_views: int = 0                        # 被取樣的次數
    
    # 相位標籤
    phase_created: str = "seed"             # 創建時的節律相位
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為 JSON 序列化字典。"""
        return asdict(self)
    
    def update_priority_weight(self, reward_delta: float, n_views: int):
        """基於取樣次數和獎勵變化更新優先級權重。"""
        # 老的經驗優先級下降
        age_factor = 1.0 / max(1, n_views + 1)
        # 高獎勵經驗優先級上升
        reward_boost = 1.0 + reward_delta * 0.5
        self.priority_weight = age_factor * reward_boost


@dataclass
class ReplayBufferConfig:
    """重放緩衝區配置。"""
    
    max_size: int = 10000                   # 最大樣本數
    min_learning_value: float = 0.3         # 最低學習價值閾值以接受
    batch_size: int = 32                    # 取樣批次大小
    use_per: bool = True                    # 啟用優先經驗重放
    per_alpha: float = 0.6                  # PER 優先級指數（0=uniform, 1=pure priority）
    per_beta: float = 0.4                   # PER 重要性取樣指數
    memory_path: Path = field(default_factory=lambda: Path("./memory/replay_buffer"))
    
    # 技能特定的子緩衝區
    skill_buffers_enabled: bool = True
    skill_buffer_ratio: float = 0.3         # 技能緩衝區占總容量的百分比


# ============================================================================
# Main Replay Buffer
# ============================================================================

class ReplayBuffer:
    """記憶驅動的經驗重放緩衝區。"""
    
    def __init__(self, config: Optional[ReplayBufferConfig] = None):
        """初始化重放緩衝區。
        
        Args:
            config: ReplayBufferConfig 實例（使用默認值如果未提供）
        """
        self.config = config or ReplayBufferConfig()
        self.config.memory_path.mkdir(parents=True, exist_ok=True)
        
        # 主緩衝區（環形緩衝區實現）
        self._buffer: Dict[str, ExperienceSample] = {}
        self._buffer_order: deque = deque(maxlen=self.config.max_size)
        
        # 技能特定的子緩衝區
        self._skill_buffers: Dict[str, deque] = {}
        
        # 統計
        self._stats = {
            "total_added": 0,
            "total_sampled": 0,
            "total_removed": 0,
            "buffer_utilization": 0.0,
        }
        
        logger.info(f"[ReplayBuffer] 初始化 (max_size={self.config.max_size}, use_per={self.config.use_per})")
    
    def add(self, 
            observation: Dict[str, Any],
            action: Dict[str, Any],
            reward: float,
            next_observation: Dict[str, Any],
            done: bool,
            *,
            episode_id: str,
            memory_id: str,
            skill_tag: str,
            importance: float,
            learning_value: float,
            phase_created: str = "seed") -> str:
        """添加經驗樣本到緩衝區。
        
        Args:
            observation: 狀態觀察
            action: 採取的行動
            reward: 獎勵信號（0-1）
            next_observation: 後續狀態
            done: 情節是否結束
            episode_id: 源情節 ID
            memory_id: 原始記憶 ID
            skill_tag: 技能類別
            importance: 記憶重要性（0-1）
            learning_value: 學習價值（0-1）
            phase_created: 創建時的節律相位
        
        Returns:
            樣本 ID
        """
        # 檢查學習價值是否足夠高
        if learning_value < self.config.min_learning_value:
            logger.debug(f"[ReplayBuffer] 拒絕樣本 (learning_value={learning_value:.3f} < {self.config.min_learning_value})")
            return ""
        
        # 生成樣本 ID
        sample_id = f"{episode_id}_{memory_id}_{datetime.now().timestamp()}"
        
        # 創建樣本
        sample = ExperienceSample(
            sample_id=sample_id,
            episode_id=episode_id,
            memory_id=memory_id,
            observation=observation,
            action=action,
            reward=reward,
            next_observation=next_observation,
            done=done,
            skill_tag=skill_tag,
            importance=importance,
            learning_value=learning_value,
            phase_created=phase_created,
        )
        
        # 檢查緩衝區是否已滿
        if len(self._buffer) >= self.config.max_size:
            # 移除舊樣本
            if self._buffer_order:
                oldest_id = self._buffer_order[0]
                if oldest_id in self._buffer:
                    del self._buffer[oldest_id]
                    self._stats["total_removed"] += 1
        
        # 添加到緩衝區
        self._buffer[sample_id] = sample
        self._buffer_order.append(sample_id)
        self._stats["total_added"] += 1
        
        # 添加到技能特定的子緩衝區
        if self.config.skill_buffers_enabled:
            if skill_tag not in self._skill_buffers:
                max_skill_size = int(self.config.max_size * self.config.skill_buffer_ratio)
                self._skill_buffers[skill_tag] = deque(maxlen=max_skill_size)
            self._skill_buffers[skill_tag].append(sample_id)
        
        # 更新使用率
        self._stats["buffer_utilization"] = len(self._buffer) / self.config.max_size
        
        logger.debug(f"[ReplayBuffer] 添加樣本 {sample_id} (skill={skill_tag}, lv={learning_value:.3f})")
        return sample_id
    
    def sample(self, 
               batch_size: Optional[int] = None,
               skill_tag: Optional[str] = None) -> Tuple[List[ExperienceSample], Dict[str, Any]]:
        """從緩衝區中取樣一個批次。
        
        Args:
            batch_size: 取樣大小（使用默認值如果未提供）
            skill_tag: 從特定技能子緩衝區取樣（None = 全局緩衝區）
        
        Returns:
            (樣本列表, 元信息字典)
        """
        batch_size = batch_size or self.config.batch_size
        
        if not self._buffer:
            logger.warning("[ReplayBuffer] 緩衝區為空，無法取樣")
            return [], {"size": 0, "success": False}
        
        # 確定取樣來源
        if skill_tag and skill_tag in self._skill_buffers:
            source_ids = list(self._skill_buffers[skill_tag])
        else:
            source_ids = list(self._buffer.keys())
        
        if not source_ids:
            return [], {"size": 0, "success": False}
        
        batch_size = min(batch_size, len(source_ids))
        
        # 取樣（使用 PER 或均勻分布）
        if self.config.use_per:
            samples, weights = self._sample_with_per(source_ids, batch_size)
        else:
            sampled_ids = random.sample(source_ids, batch_size)
            samples = [self._buffer[sid] for sid in sampled_ids]
            weights = None
        
        # 更新統計
        for sample in samples:
            sample.last_sampled_at = datetime.now().isoformat()
            sample.n_views += 1
        
        self._stats["total_sampled"] += len(samples)
        
        meta = {
            "batch_size": len(samples),
            "success": True,
            "skill_tag": skill_tag or "all",
            "weights": weights,
        }
        
        logger.debug(f"[ReplayBuffer] 取樣批次 (size={batch_size}, skill={skill_tag})")
        return samples, meta
    
    def _sample_with_per(self, 
                        sample_ids: List[str], 
                        batch_size: int) -> Tuple[List[ExperienceSample], List[float]]:
        """使用優先經驗重放（PER）進行取樣。
        
        Args:
            sample_ids: 候選樣本 ID
            batch_size: 取樣大小
        
        Returns:
            (樣本列表, 重要性權重列表)
        """
        # 計算優先級
        priorities = []
        for sid in sample_ids:
            sample = self._buffer[sid]
            # 優先級 = learning_value^alpha × priority_weight
            priority = (sample.learning_value ** self.config.per_alpha) * sample.priority_weight
            priorities.append(priority)
        
        # 規範化
        total_priority = sum(priorities)
        if total_priority > 0:
            probabilities = [p / total_priority for p in priorities]
        else:
            probabilities = [1.0 / len(priorities)] * len(priorities)
        
        # 根據概率進行取樣
        sampled_indices = random.choices(range(len(sample_ids)), weights=probabilities, k=batch_size)
        sampled_ids = [sample_ids[i] for i in sampled_indices]
        
        # 計算重要性取樣權重
        max_weight = (len(sample_ids) * min(probabilities)) ** (-self.config.per_beta)
        weights = []
        for idx in sampled_indices:
            prob = probabilities[idx]
            weight = (len(sample_ids) * prob) ** (-self.config.per_beta)
            normalized_weight = weight / max_weight
            weights.append(normalized_weight)
        
        samples = [self._buffer[sid] for sid in sampled_ids]
        return samples, weights
    
    def get_stats(self) -> Dict[str, Any]:
        """取得緩衝區統計。"""
        return {
            **self._stats,
            "buffer_size": len(self._buffer),
            "skill_buffers": {tag: len(ids) for tag, ids in self._skill_buffers.items()},
            "timestamp": datetime.now().isoformat(),
        }
    
    def save(self) -> Path:
        """持久化緩衝區到磁碟。
        
        Returns:
            保存路徑
        """
        path = self.config.memory_path / "buffer_state.json"
        
        # 序列化
        buffer_data = {
            "timestamp": datetime.now().isoformat(),
            "stats": self._stats,
            "samples": [sample.to_dict() for sample in self._buffer.values()],
        }
        
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(buffer_data, f, ensure_ascii=False, indent=2)
            logger.info(f"[ReplayBuffer] 保存到 {path}")
            return path
        except Exception as e:
            logger.error(f"[ReplayBuffer] 保存失敗: {e}")
            return None
    
    def load(self) -> bool:
        """從磁碟加載緩衝區。
        
        Returns:
            是否成功加載
        """
        path = self.config.memory_path / "buffer_state.json"
        
        if not path.exists():
            logger.info(f"[ReplayBuffer] 無保存狀態在 {path}")
            return False
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                buffer_data = json.load(f)
            
            self._stats = buffer_data.get("stats", {})
            self._buffer.clear()
            self._buffer_order.clear()
            
            for sample_dict in buffer_data.get("samples", []):
                # 重建 ExperienceSample
                sample = ExperienceSample(
                    sample_id=sample_dict["sample_id"],
                    episode_id=sample_dict["episode_id"],
                    memory_id=sample_dict["memory_id"],
                    observation=sample_dict["observation"],
                    action=sample_dict["action"],
                    reward=sample_dict["reward"],
                    next_observation=sample_dict["next_observation"],
                    done=sample_dict["done"],
                    skill_tag=sample_dict["skill_tag"],
                    importance=sample_dict["importance"],
                    learning_value=sample_dict["learning_value"],
                    priority_weight=sample_dict.get("priority_weight", 1.0),
                    created_at=sample_dict.get("created_at"),
                    last_sampled_at=sample_dict.get("last_sampled_at"),
                    n_views=sample_dict.get("n_views", 0),
                    phase_created=sample_dict.get("phase_created", "seed"),
                )
                self._buffer[sample.sample_id] = sample
                self._buffer_order.append(sample.sample_id)
            
            logger.info(f"[ReplayBuffer] 從 {path} 加載 {len(self._buffer)} 樣本")
            return True
        except Exception as e:
            logger.error(f"[ReplayBuffer] 加載失敗: {e}")
            return False
