"""
ClawOS Learning Layer v3.0
==========================

Layer 4: 學習層 —— 從「記憶驅動」進化為「權重驅動」的關鍵。

模組:
    - MetaLearnerV4: TD(λ) 價值函數 + 吸引子狀態 + 元獎勵
    - HybridLearningScheduler: 五種觸發條件 + 資源熔斷
    - LoRATrainer: 實際 LoRA 微調實現
    - AdapterManager: 適配器版本管理 + 影子模式
    - PhaseEfficacyTracker: 相位效能追蹤

Author: Claw + Ouyang
Version: 3.0.0
"""

from .phase_efficacy import PhaseEfficacyTracker, PhaseEfficacyRecord
from .meta_learner import MetaLearnerV4, AttractorState
from .hybrid_scheduler import HybridLearningScheduler, TrainingTrigger
from .lora_trainer import LoRATrainer, LoRATrainerConfig
from .adapter_manager import AdapterManager, AdapterInfo

__all__ = [
    "PhaseEfficacyTracker",
    "PhaseEfficacyRecord",
    "MetaLearnerV4",
    "AttractorState",
    "HybridLearningScheduler",
    "TrainingTrigger",
    "LoRATrainer",
    "LoRATrainerConfig",
    "AdapterManager",
    "AdapterInfo",
]
