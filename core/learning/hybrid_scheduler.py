"""
ClawOS Hybrid Learning Scheduler v3.0
======================================

混合學習調度器 —— 智能判斷何時觸發訓練。

五種觸發條件（Q1V2 + v3.0 新增）：
1. BUFFER_FULL: 訓練樣本 ≥ 閾值
2. RESONANCE: 最近樣本高質量共振
3. DEFICIT: 效能明顯下降
4. PHASE_IMBALANCE: 某相位樣本嚴重不足
5. IDLE_TRIGGER: 系統空閒超過閾值

v3.0 安全約束：
- 資源不足時自動暫停
- 連續訓練後效能未提升 → 建議回滾
- 最少訓練間隔保護

Author: Claw + Ouyang
Version: 3.0.0
"""

import logging
import time
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

logger = logging.getLogger("claw.learning.scheduler")


class TrainingTrigger(Enum):
    """訓練觸發類型"""
    NONE = "none"
    BUFFER_FULL = "buffer_full"
    RESONANCE = "resonance"
    DEFICIT = "deficit"
    PHASE_IMBALANCE = "phase_imbalance"
    IDLE = "idle_trigger"
    MANUAL = "manual"


@dataclass
class SchedulerConfig:
    """排程器配置"""

    # BUFFER_FULL 觸發
    buffer_full_threshold: int = 100       # 樣本數 ≥ 此值觸發

    # RESONANCE 觸發
    resonance_window: int = 20            # 最近 N 個樣本
    resonance_quality_threshold: float = 0.85  # 質量 ≥ 此值的比例
    resonance_sample_ratio: float = 0.5    # ≥ 此比例觸發

    # DEFICIT 觸發
    deficit_threshold: float = 0.15       # 效能下降 ≥ 此值觸發

    # PHASE_IMBALANCE 觸發
    imbalance_ratio_threshold: float = 0.1  # 樣本最少的相位 < 平均的此比例

    # IDLE 觸發
    idle_time_threshold: float = 1800.0   # 空閒秒數 ≥ 此值觸發 (30分鐘)

    # 安全約束
    min_training_interval: float = 300.0  # 最少訓練間隔 (5分鐘)
    max_consecutive_trainings: int = 3    # 連續訓練次數限制
    cooldown_after_rollback: float = 900.0  # 回滾後冷卻 (15分鐘)


class HybridLearningScheduler:
    """
    混合學習排程器。

    五種觸發條件組合判斷，確保訓練只在最佳時機進行。
    """

    def __init__(self, config: Optional[SchedulerConfig] = None):
        self.config = config or SchedulerConfig()

        # 追蹤狀態
        self._last_training_time: float = 0.0
        self._consecutive_trainings: int = 0
        self._last_idle_start: float = 0.0
        self._is_idle: bool = False
        self._samples_since_last_train: int = 0

        # 觸發歷史
        self._trigger_history: List[Dict[str, Any]] = []

        logger.info("[HybridScheduler] 初始化完成")

    def check_triggers(self,
                       buffer_size: int,
                       recent_quality: List[float],
                       efficacy_tracker,  # PhaseEfficacyTracker
                       phase_sample_counts: Dict[str, int],
                       resource_available: bool = True) -> List[TrainingTrigger]:
        """
        檢查所有觸發條件。

        Args:
            buffer_size: 緩衝區大小
            recent_quality: 最近樣本的品質分數 [0..1]
            efficacy_tracker: PhaseEfficacyTracker 實例
            phase_sample_counts: 各相位的樣本數量
            resource_available: 資源是否足夠（VRAM/CPU）

        Returns:
            觸發的 TrainingTrigger 列表
        """
        triggers: List[TrainingTrigger] = []

        # 安全檢查：資源不足時不觸發
        if not resource_available:
            logger.debug("[Scheduler] 資源不足，跳過檢查")
            return []

        # 安全檢查：訓練間隔保護
        if time.time() - self._last_training_time < self.config.min_training_interval:
            logger.debug("[Scheduler] 訓練間隔保護，跳過檢查")
            return []

        # 安全檢查：連續訓練限制
        if self._consecutive_trainings >= self.config.max_consecutive_trainings:
            logger.warning("[Scheduler] 連續訓練次數達上限，建議回滾後再評估")
            return []

        # 1. BUFFER_FULL
        if buffer_size >= self.config.buffer_full_threshold:
            triggers.append(TrainingTrigger.BUFFER_FULL)
            logger.info(
                f"[Scheduler] BUFFER_FULL: {buffer_size}/{self.config.buffer_full_threshold}"
            )

        # 2. RESONANCE
        if recent_quality and len(recent_quality) >= self.config.resonance_window:
            quality_samples = recent_quality[-self.config.resonance_window:]
            high_quality_ratio = sum(
                1 for q in quality_samples if q >= self.config.resonance_quality_threshold
            ) / len(quality_samples)

            if high_quality_ratio >= self.config.resonance_sample_ratio:
                triggers.append(TrainingTrigger.RESONANCE)
                logger.info(f"[Scheduler] RESONANCE: {high_quality_ratio:.0%} 高品質樣本")

        # 3. DEFICIT
        if efficacy_tracker:
            deficit = efficacy_tracker.detect_deficit(
                threshold=self.config.deficit_threshold
            )
            if deficit and deficit.get("severity") in ("medium", "high"):
                triggers.append(TrainingTrigger.DEFICIT)
                logger.warning(
                    f"[Scheduler] DEFICIT: 嚴重度={deficit['severity']}, "
                    f"總下降={deficit['total_deficit']:.3f}"
                )

        # 4. PHASE_IMBALANCE
        if phase_sample_counts and len(phase_sample_counts) >= 2:
            total = sum(phase_sample_counts.values())
            avg = total / len(phase_sample_counts)
            min_phase = min(phase_sample_counts, key=phase_sample_counts.get)
            min_count = phase_sample_counts[min_phase]

            if avg > 0 and min_count < avg * self.config.imbalance_ratio_threshold:
                triggers.append(TrainingTrigger.PHASE_IMBALANCE)
                logger.info(
                    f"[Scheduler] PHASE_IMBALANCE: {min_phase} 樣本數={min_count}, "
                    f"平均={avg:.0f}"
                )

        # 5. IDLE_TRIGGER
        if self._is_idle and self._last_idle_start > 0:
            idle_duration = time.time() - self._last_idle_start
            if idle_duration >= self.config.idle_time_threshold:
                triggers.append(TrainingTrigger.IDLE)
                logger.info(f"[Scheduler] IDLE: {idle_duration:.0f}s 空閒")

        # 記錄檢查
        trigger_names = [t.value for t in triggers]
        self._trigger_history.append({
            "timestamp": time.time(),
            "triggers": trigger_names,
            "buffer_size": buffer_size,
        })

        if len(self._trigger_history) > 100:
            self._trigger_history = self._trigger_history[-100:]

        if triggers:
            logger.info(f"[Scheduler] 觸發訓練: {trigger_names}")
        else:
            logger.debug(f"[Scheduler] 無觸發條件")

        return triggers

    def on_training_start(self):
        """訓練開始時調用。"""
        self._last_training_time = time.time()
        self._consecutive_trainings += 1
        self._samples_since_last_train = 0
        logger.info(f"[Scheduler] 訓練開始 (連續第 {self._consecutive_trainings} 次)")

    def on_training_complete(self, improved: bool = True):
        """訓練完成時調用。"""
        if improved:
            self._consecutive_trainings = 0  # 效能提升，重置計數
        logger.info(
            f"[Scheduler] 訓練完成 (改進={improved}, "
            f"連續次數={self._consecutive_trainings})"
        )

    def on_rollback(self):
        """回滾後調用。"""
        self._consecutive_trainings = 0
        self._last_training_time = time.time()  # 延遲下次訓練
        logger.warning("[Scheduler] 回滾完成，進入冷卻期")

    def set_idle(self, is_idle: bool):
        """設置空閒狀態（由 AutonomousClaw 調用）。"""
        if is_idle and not self._is_idle:
            self._last_idle_start = time.time()
        elif not is_idle:
            self._last_idle_start = 0.0
        self._is_idle = is_idle

    def should_suggest_rollback(self) -> bool:
        """判斷是否應建議回滾。"""
        return self._consecutive_trainings >= self.config.max_consecutive_trainings

    def get_status(self) -> Dict[str, Any]:
        return {
            "last_training_time": self._last_training_time,
            "consecutive_trainings": self._consecutive_trainings,
            "is_idle": self._is_idle,
            "idle_duration": (
                time.time() - self._last_idle_start if self._is_idle else 0
            ),
            "recent_triggers": self._trigger_history[-5:] if self._trigger_history else [],
        }
