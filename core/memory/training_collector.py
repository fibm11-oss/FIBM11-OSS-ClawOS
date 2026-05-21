"""
ClawOS Training Collector v3.0
===============================

收集訓練數據以進行技能優化。將記憶轉換為訓練樣本。

設計特性：
- 監視 L1 記憶為低重要性/高學習價值的樣本
- 根據相位提取不同類型的訓練數據
- 計算獎勵信號（基於結果、時間效率、能量效率）
- 與 ReplayBuffer 整合以形成訓練管道
- 支持相位特定的訓練策略（seed=細化，sprout=探索，bloom=優化）

v3.0 改進：
- 與 Q6 節律引擎集成的時間感知收集
- 與 ContextEnergy 集成以進行能量感知
- 支持技能標記自動提取
- 優先級排序以進行高效學習

Author: Claw
Version: 3.0.0
"""

import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum

logger = logging.getLogger("claw.memory.training_collector")


# ============================================================================
# Data Structures
# ============================================================================

class TrainingDataType(Enum):
    """訓練數據類型。"""
    DECISION = "decision"          # 決策/規劃數據
    CODE_GENERATION = "code"       # 代碼生成
    REASONING = "reasoning"        # 推理/分析
    DIALOGUE = "dialogue"          # 對話/交互
    TOOL_USE = "tool_use"          # 工具調用
    ERROR_RECOVERY = "error_recovery"  # 錯誤恢復
    MEMORY_CONSOLIDATION = "memory"  # 記憶鞏固


class TrainingPhaseStrategy(Enum):
    """按相位的訓練策略。"""
    SEED_REFINE = "seed_refine"        # seed 相位：細化已知策略
    SPROUT_EXPLORE = "sprout_explore"  # sprout 相位：探索新方向
    BLOOM_OPTIMIZE = "bloom_optimize"  # bloom 相位：優化執行
    FRUIT_CONSOLIDATE = "fruit_consolidate"  # fruit 相位：鞏固經驗


@dataclass
class TrainingSample:
    """個別訓練樣本的元數據。"""
    
    memory_id: str                  # 源記憶 ID
    episode_id: str                 # 源情節 ID
    data_type: TrainingDataType     # 訓練數據類型
    phase_strategy: TrainingPhaseStrategy  # 應用的相位策略
    
    # 獎勵計算（Q1V2 風格）
    outcome_reward: float           # 0-1，基於結果
    efficiency_reward: float        # 0-1，基於時間/資源
    energy_reward: float            # 0-1，基於能量效率
    composite_reward: float         # 最終獎勵
    
    # 優先級
    learning_value: float           # 0-1，估計學習價值
    difficulty_level: float         # 0-1，任務難度
    novelty_score: float            # 0-1，新穎性
    
    # 元數據
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    phase_at_collection: str = "seed"


@dataclass
class CollectorConfig:
    """訓練收集器配置。"""
    
    # 收集閾值
    min_outcome_reward: float = 0.3
    min_learning_value: float = 0.4
    
    # 相位策略參數
    phase_strategies: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "seed": {"exploration": 0.2, "precision": 0.9, "weight": 1.0},
        "sprout": {"exploration": 0.8, "precision": 0.5, "weight": 1.2},
        "bloom": {"exploration": 0.5, "precision": 0.8, "weight": 1.0},
        "fruit": {"exploration": 0.1, "precision": 0.95, "weight": 0.8},
    })
    
    # 獎勵權重
    reward_weights: Dict[str, float] = field(default_factory=lambda: {
        "outcome": 0.5,
        "efficiency": 0.3,
        "energy": 0.2,
    })
    
    memory_path: Path = field(default_factory=lambda: Path("./memory/training"))


# ============================================================================
# Training Collector
# ============================================================================

class TrainingCollector:
    """從記憶中收集訓練數據。"""
    
    def __init__(self, config: Optional[CollectorConfig] = None):
        """初始化訓練收集器。
        
        Args:
            config: CollectorConfig 實例
        """
        self.config = config or CollectorConfig()
        self.config.memory_path.mkdir(parents=True, exist_ok=True)
        
        # 收集的訓練樣本
        self._samples: List[TrainingSample] = []
        
        # 統計
        self._stats = {
            "total_processed": 0,
            "total_accepted": 0,
            "total_rejected": 0,
            "by_data_type": {},
            "by_phase_strategy": {},
        }
        
        logger.info(f"[TrainingCollector] 初始化")
    
    def collect_from_memory(self,
                           memory_entry: Dict[str, Any],
                           episode_id: str,
                           current_phase: str,
                           rhythm_state: Optional[Dict[str, Any]] = None) -> Optional[TrainingSample]:
        """從記憶條目中收集訓練樣本。
        
        Args:
            memory_entry: 記憶字典（來自 L1 或低優先級 L2）
            episode_id: 所屬情節 ID
            current_phase: 當前節律相位
            rhythm_state: 可選的節律狀態信息
        
        Returns:
            TrainingSample 如果被接受，否則為 None
        """
        self._stats["total_processed"] += 1
        
        # 提取基本信息
        memory_id = memory_entry.get("id", "unknown")
        content = memory_entry.get("content", {})
        importance = memory_entry.get("importance", 0.5)
        
        # 檢查記憶是否有訓練價值
        # 低重要性 + 高學習潛力 = 好候選
        learning_value = self._estimate_learning_value(content, importance)
        
        if learning_value < self.config.min_learning_value:
            self._stats["total_rejected"] += 1
            logger.debug(f"[Collector] 拒絕 {memory_id} (lv={learning_value:.3f})")
            return None
        
        # 識別訓練數據類型
        data_type = self._classify_data_type(content)
        
        # 確定相位策略
        phase_strategy = self._get_phase_strategy(current_phase)
        
        # 計算獎勵信號
        outcome_reward = self._compute_outcome_reward(content)
        efficiency_reward = self._compute_efficiency_reward(content)
        energy_reward = self._compute_energy_reward(content, rhythm_state)
        
        # 檢查結果獎勵是否足夠高
        if outcome_reward < self.config.min_outcome_reward:
            self._stats["total_rejected"] += 1
            logger.debug(f"[Collector] 拒絕 {memory_id} (outcome={outcome_reward:.3f})")
            return None
        
        # 計算複合獎勵
        composite = (
            self.config.reward_weights["outcome"] * outcome_reward +
            self.config.reward_weights["efficiency"] * efficiency_reward +
            self.config.reward_weights["energy"] * energy_reward
        )
        
        # 計算額外的優先級指標
        difficulty = self._compute_difficulty_level(content)
        novelty = self._compute_novelty_score(content)
        
        # 建立訓練樣本
        sample = TrainingSample(
            memory_id=memory_id,
            episode_id=episode_id,
            data_type=data_type,
            phase_strategy=phase_strategy,
            outcome_reward=outcome_reward,
            efficiency_reward=efficiency_reward,
            energy_reward=energy_reward,
            composite_reward=composite,
            learning_value=learning_value,
            difficulty_level=difficulty,
            novelty_score=novelty,
            phase_at_collection=current_phase,
        )
        
        # 添加到收集的樣本
        self._samples.append(sample)
        
        # 更新統計
        self._stats["total_accepted"] += 1
        data_type_key = data_type.value
        self._stats["by_data_type"][data_type_key] = self._stats["by_data_type"].get(data_type_key, 0) + 1
        
        phase_key = phase_strategy.value
        self._stats["by_phase_strategy"][phase_key] = self._stats["by_phase_strategy"].get(phase_key, 0) + 1
        
        logger.debug(f"[Collector] 接受 {memory_id} (type={data_type.value}, reward={composite:.3f})")
        return sample
    
    def get_batch(self, 
                  batch_size: int = 32,
                  data_type: Optional[TrainingDataType] = None,
                  phase_strategy: Optional[TrainingPhaseStrategy] = None,
                  min_reward: float = 0.0) -> List[TrainingSample]:
        """取得訓練批次。
        
        Args:
            batch_size: 批次大小
            data_type: 可選過濾按數據類型
            phase_strategy: 可選過濾按相位策略
            min_reward: 最小複合獎勵
        
        Returns:
            TrainingSample 列表
        """
        # 過濾
        filtered = self._samples
        
        if data_type:
            filtered = [s for s in filtered if s.data_type == data_type]
        
        if phase_strategy:
            filtered = [s for s in filtered if s.phase_strategy == phase_strategy]
        
        if min_reward > 0:
            filtered = [s for s in filtered if s.composite_reward >= min_reward]
        
        # 按獎勵排序（降序）
        filtered.sort(key=lambda s: s.composite_reward, reverse=True)
        
        # 取前 batch_size 個
        return filtered[:batch_size]
    
    def clear(self):
        """清除收集的樣本。"""
        self._samples.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """取得收集統計。"""
        return {
            **self._stats,
            "current_samples": len(self._samples),
            "timestamp": datetime.now().isoformat(),
        }
    
    # ========================================================================
    # Internal Methods
    # ========================================================================
    
    def _estimate_learning_value(self, content: Dict[str, Any], importance: float) -> float:
        """估計記憶的學習價值。
        
        邏輯：
        - 低重要性記憶有更高的學習潛力（需要改進）
        - 包含錯誤/失敗的記憶有高學習價值
        - 包含新工具/技能的記憶有高學習價值
        """
        # 基線：低重要性有利
        base = max(0.3, 1.0 - importance)
        
        # 錯誤恢復提升
        if content.get("is_error_recovery", False):
            base += 0.3
        
        # 新穎性提升
        if content.get("contains_new_patterns", False):
            base += 0.2
        
        return min(1.0, base)
    
    def _classify_data_type(self, content: Dict[str, Any]) -> TrainingDataType:
        """根據內容分類訓練數據類型。"""
        if content.get("type") == "code":
            return TrainingDataType.CODE_GENERATION
        elif content.get("type") == "decision":
            return TrainingDataType.DECISION
        elif content.get("type") == "error":
            return TrainingDataType.ERROR_RECOVERY
        elif content.get("type") == "dialogue":
            return TrainingDataType.DIALOGUE
        elif content.get("is_tool_call", False):
            return TrainingDataType.TOOL_USE
        else:
            return TrainingDataType.REASONING
    
    def _get_phase_strategy(self, phase: str) -> TrainingPhaseStrategy:
        """根據當前相位選擇訓練策略。"""
        phase_map = {
            "seed": TrainingPhaseStrategy.SEED_REFINE,
            "sprout": TrainingPhaseStrategy.SPROUT_EXPLORE,
            "bloom": TrainingPhaseStrategy.BLOOM_OPTIMIZE,
            "fruit": TrainingPhaseStrategy.FRUIT_CONSOLIDATE,
        }
        return phase_map.get(phase, TrainingPhaseStrategy.SEED_REFINE)
    
    def _compute_outcome_reward(self, content: Dict[str, Any]) -> float:
        """根據結果計算獎勵。"""
        # 成功 = 高獎勵
        if content.get("success", False):
            return 0.8
        
        # 部分成功 = 中等獎勵
        if content.get("partial_success", False):
            return 0.5
        
        # 失敗但可回復 = 低獎勵
        if content.get("is_error_recovery", False):
            return 0.3
        
        return 0.1
    
    def _compute_efficiency_reward(self, content: Dict[str, Any]) -> float:
        """根據效率計算獎勵。"""
        # 時間效率
        execution_time = content.get("execution_time", 1.0)
        time_efficiency = max(0.1, 1.0 - min(execution_time / 10.0, 0.9))
        
        # 工具使用效率
        tools_used = content.get("tools_used", [])
        tool_efficiency = min(len(tools_used) / 3, 1.0)  # 最佳 = 3 工具
        
        return 0.7 * time_efficiency + 0.3 * tool_efficiency
    
    def _compute_energy_reward(self, content: Dict[str, Any], rhythm_state: Optional[Dict[str, Any]] = None) -> float:
        """根據能量效率計算獎勵。"""
        # 檢查是否在高能量相位完成
        if rhythm_state and rhythm_state.get("phase") == "bloom":
            return 0.9  # 高獎勵用於在 bloom 相位的高效完成
        
        # 默認
        return 0.5
    
    def _compute_difficulty_level(self, content: Dict[str, Any]) -> float:
        """估計任務難度。"""
        # 長執行時間 = 難度高
        time_factor = min(content.get("execution_time", 1.0) / 10.0, 1.0)
        
        # 多工具使用 = 難度高
        tools_factor = min(len(content.get("tools_used", [])) / 5, 1.0)
        
        return 0.6 * time_factor + 0.4 * tools_factor
    
    def _compute_novelty_score(self, content: Dict[str, Any]) -> float:
        """計算新穎性得分。"""
        if content.get("contains_new_patterns", False):
            return 0.9
        
        if content.get("is_error_recovery", False):
            return 0.7
        
        return 0.3
