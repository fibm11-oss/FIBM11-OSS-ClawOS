"""
ClawOS Rhythm Layer v3.0
=========================

節律層 - 系統的時間維度和認知相位引擎。

Author: Claw
Version: 3.0.0
"""

from .q6_rhythm_engine import Q6RhythmEngine, RhythmState, Phase
from .context_energy import ContextEnergy, TaskType
from .phase_guidance import PhaseGuidance, PhaseBehaviorWeights
from .hexagram_semantics import (
    get_hexagram_semantic,
    get_phase_from_hexagram,
    get_behavior_weights_for_hexagram,
)

__all__ = [
    # Core engines
    "Q6RhythmEngine",
    "ContextEnergy",
    "PhaseGuidance",
    
    # Data classes
    "RhythmState",
    "PhaseBehaviorWeights",
    
    # Enums
    "Phase",
    "TaskType",
    
    # Utilities
    "get_hexagram_semantic",
    "get_phase_from_hexagram",
    "get_behavior_weights_for_hexagram",
]


class RhythmLayer:
    """
    統一的節律層接口。
    
    整合 Rhythm、Energy、PhaseGuidance 的協調器。
    """
    
    def __init__(self, storage_path: str = "./memory/rhythm_state"):
        self.rhythm_engine = Q6RhythmEngine(storage_path=storage_path)
        self.context_energy = ContextEnergy(rhythm_engine=self.rhythm_engine)
        self.phase_guidance = PhaseGuidance()
    
    def step(self) -> RhythmState:
        """
        推進節律一步。
        
        Returns:
            更新後的節律狀態
        """
        return self.rhythm_engine.step()
    
    def get_state(self) -> RhythmState:
        """獲取當前節律狀態"""
        return self.rhythm_engine.get_state()
    
    def update_energy(self, **kwargs) -> float:
        """更新能量狀態"""
        return self.context_energy.update(**kwargs)
    
    def get_behavior_weights(self) -> dict:
        """獲取當前相位的行為權重"""
        phase = self.rhythm_engine.get_phase()
        return self.phase_guidance.get_behavior_weights(phase).to_dict()
    
    def export_state(self) -> dict:
        """導出完整節律層狀態"""
        return {
            "rhythm": self.rhythm_engine.export_state(),
            "energy": self.context_energy.get_energy_state(),
            "guidance": {
                "phase": self.rhythm_engine.get_phase(),
                "recommended_activities": self.phase_guidance.get_recommended_activities(
                    self.rhythm_engine.get_phase()
                ),
            }
        }
