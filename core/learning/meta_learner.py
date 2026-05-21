"""
ClawOS MetaLearnerV4 v3.0
==========================

元學習器 —— 在線自適應價值函數學習。

核心功能（基於 Q1V2 MetaLearnerV4 設計）：
- TD(λ) 自適應價值函數更新
- 每相位一個吸引子狀態
- 元獎勵計算（內在 + 外在 + 好奇心）
- 與 ValueSystem 的 learning_modifier 對接

Author: Claw + Ouyang
Version: 3.0.0
"""

import json
import logging
import math
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger("claw.learning.meta_learner")


@dataclass
class AttractorState:
    """吸引子狀態 —— 每個相位一個吸引子。"""
    phase: str
    center: List[float]      # 吸引子中心向量（簡化為 6 維）
    strength: float = 0.5    # 吸引子強度 [0, 1]
    stability: float = 0.5   # 穩定性 [0, 1]
    n_updates: int = 0       # 更新次數

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "center": self.center,
            "strength": self.strength,
            "stability": self.stability,
            "n_updates": self.n_updates,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AttractorState":
        return cls(
            phase=data["phase"],
            center=data["center"],
            strength=data.get("strength", 0.5),
            stability=data.get("stability", 0.5),
            n_updates=data.get("n_updates", 0),
        )


class MetaLearnerV4:
    """
    元學習器 —— 自適應價值函數 + 吸引子狀態管理。

    狀態特徵向量 (6 維，ClawOS 特定):
    [0] 任務成功率
    [1] 平均反思準確率
    [2] 記憶飽和度
    [3] 當前能量值
    [4] 工具使用率
    [5] 相位穩定性

    TD(λ) 更新:
    δ = r + γ × V(s') - V(s)
    V(s) ← V(s) + α × δ × e(s)
    其中 e(s) 是資格跡
    """

    def __init__(self, persistence_path: str = "./memory/learning/meta_state.json"):
        self.persistence_path = Path(persistence_path)
        self.persistence_path.parent.mkdir(parents=True, exist_ok=True)

        # TD(λ) 參數
        self.alpha = 0.05         # 學習率
        self.gamma = 0.9          # 折扣因子
        self.lambd = 0.7          # TD(λ) 衰減率
        self.trace_decay = 0.95   # 資格跡衰減

        # 價值函數 (簡化：6 維線性權重)
        self._value_weights: List[float] = [0.5] * 6
        self._eligibility_trace: List[float] = [0.0] * 6

        # 吸引子狀態（每相位一個）
        self._attractors: Dict[str, AttractorState] = {
            "seed": AttractorState(phase="seed", center=[0.3, 0.8, 0.5, 0.5, 0.5, 0.7]),
            "sprout": AttractorState(phase="sprout", center=[0.7, 0.5, 0.6, 0.8, 0.8, 0.6]),
            "bloom": AttractorState(phase="bloom", center=[0.6, 0.7, 0.7, 0.7, 0.6, 0.5]),
            "fruit": AttractorState(phase="fruit", center=[0.9, 0.9, 0.8, 0.4, 0.3, 0.8]),
        }

        # 元獎勵組件權重
        self.reward_weights = {
            "extrinsic": 0.5,    # 外在獎勵（任務成功與否）
            "intrinsic": 0.3,    # 內在獎勵（學習進展）
            "curiosity": 0.2,    # 好奇心獎勵（新狀態探索）
        }

        # 統計
        self._total_updates = 0
        self._total_reward = 0.0
        self._reward_history: List[float] = []

        self._load()
        logger.info("[MetaLearnerV4] 初始化完成")

    def get_state_vector(self, accuracy: float, efficiency: float,
                          memory_load: float, energy: float,
                          tool_usage: float, phase_stability: float) -> List[float]:
        """構建 6 維狀態特徵向量。"""
        return [
            min(1.0, max(0.0, accuracy)),           # [0] 準確率
            min(1.0, max(0.0, efficiency)),          # [1] 效率
            min(1.0, max(0.0, memory_load)),         # [2] 記憶負載
            min(1.0, max(0.0, energy)),              # [3] 能量
            min(1.0, max(0.0, tool_usage)),          # [4] 工具使用
            min(1.0, max(0.0, phase_stability)),     # [5] 相位穩定性
        ]

    def predict_value(self, state: List[float]) -> float:
        """線性價值函數預測 V(s)。"""
        return sum(w * s for w, s in zip(self._value_weights, state))

    def update(self, state: List[float], reward: float,
               next_state: Optional[List[float]] = None) -> float:
        """
        TD(λ) 更新價值函數。

        Returns:
            TD 誤差 δ
        """
        # 計算 TD 誤差
        v_current = self.predict_value(state)

        if next_state:
            v_next = self.predict_value(next_state)
            td_error = reward + self.gamma * v_next - v_current
        else:
            td_error = reward - v_current

        # 更新資格跡
        for i in range(len(self._eligibility_trace)):
            self._eligibility_trace[i] = (
                self.trace_decay * self.gamma * self.lambd * self._eligibility_trace[i]
                + state[i]
            )

        # 更新權重
        for i in range(len(self._value_weights)):
            self._value_weights[i] += self.alpha * td_error * self._eligibility_trace[i]

        # 限制權重範圍
        self._value_weights = [min(2.0, max(-1.0, w)) for w in self._value_weights]

        # 更新統計
        self._total_updates += 1
        self._total_reward += reward
        self._reward_history.append(reward)

        if len(self._reward_history) > 200:
            self._reward_history = self._reward_history[-200:]

        logger.debug(
            f"[MetaLearner] TD 更新: δ={td_error:.4f}, "
            f"V(s)={v_current:.3f}, reward={reward:.3f}"
        )
        return td_error

    def compute_meta_reward(self, accuracy: float, efficiency: float,
                            state: List[float], phase: str) -> float:
        """
        計算元獎勵 —— 複合信號用於調製價值學習。

        外在獎勵: 基於任務結果
        內在獎勵: 基於預測誤差（學習進展）
        好奇心獎勵: 基於狀態新穎性
        """
        # 外在獎勵
        extrinsic = 0.5 * accuracy + 0.5 * efficiency

        # 內在獎勵（TD 誤差的絕對值 = 學習信號強度）
        v_pred = self.predict_value(state)
        intrinsic = abs(extrinsic - v_pred)  # 預測誤差作為學習進展

        # 好奇心獎勵（與吸引子中心的距離 = 新穎性）
        attractor = self._attractors.get(phase)
        if attractor:
            distance = math.sqrt(
                sum((s - c) ** 2 for s, c in zip(state, attractor.center))
            )
            # 正常化距離到 [0, 1]
            curiosity = min(1.0, distance / 1.5)
        else:
            curiosity = 0.3

        # 加權組合
        reward = (
            self.reward_weights["extrinsic"] * extrinsic +
            self.reward_weights["intrinsic"] * intrinsic +
            self.reward_weights["curiosity"] * curiosity
        )

        return min(1.0, max(0.0, reward))

    def update_attractor(self, phase: str, state: List[float],
                         alpha: float = 0.1) -> None:
        """更新吸引子狀態（移動平均）。"""
        if phase not in self._attractors:
            return

        attractor = self._attractors[phase]

        # 移動平均更新吸引子中心
        attractor.center = [
            (1 - alpha) * c + alpha * s
            for c, s in zip(attractor.center, state)
        ]

        attractor.n_updates += 1
        attractor.stability = min(1.0, attractor.n_updates / 50.0)
        attractor.strength = min(1.0, attractor.stability * 0.8 + 0.2)

        logger.debug(
            f"[MetaLearner] 吸引子更新: phase={phase}, "
            f"strength={attractor.strength:.2f}, n_updates={attractor.n_updates}"
        )

    def get_learning_modifier(self, phase: str) -> Dict[str, float]:
        """
        為 ValueSystem 生成 learning_modifier。

        這連接到設計文檔中的 ValueSystem.get_effective_weights()。
        """
        attractor = self._attractors.get(phase)
        if not attractor:
            return {}

        # 基於吸引子強度調整價值權重修正因子
        strength = attractor.strength

        return {
            # 高穩定性 → 增加這些價值的權重
            "efficiency": 1.0 + 0.1 * strength,
            "precision": 1.0 + 0.1 * strength,
            # 高穩定性 → 減少這些價值的權重（更專注）
            "exploration": 1.0 - 0.1 * strength,
            "creativity": 1.0 - 0.05 * strength,
            "autonomy": 1.0 + 0.05 * strength,
        }

    def get_value_weights(self) -> List[float]:
        """返回當前價值權重（用於分析）。"""
        return list(self._value_weights)

    def get_average_reward(self, window: int = 20) -> float:
        """最近 N 次平均獎勵。"""
        recent = self._reward_history[-window:]
        if not recent:
            return 0.0
        return sum(recent) / len(recent)

    def get_status(self) -> Dict[str, Any]:
        return {
            "total_updates": self._total_updates,
            "value_weights": self.get_value_weights(),
            "attractors": {
                phase: a.to_dict() for phase, a in self._attractors.items()
            },
            "average_reward": self.get_average_reward(),
            "reward_weights": self.reward_weights,
        }

    def save(self):
        """持久化元學習器狀態。"""
        try:
            data = {
                "value_weights": self._value_weights,
                "total_updates": self._total_updates,
                "total_reward": self._total_reward,
                "attractors": {
                    phase: a.to_dict() for phase, a in self._attractors.items()
                },
                "timestamp": datetime.now().isoformat(),
            }
            with open(self.persistence_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug("[MetaLearner] 狀態已保存")
        except Exception as e:
            logger.error(f"[MetaLearner] 保存失敗: {e}")

    def _load(self):
        """加載持久化狀態。"""
        if self.persistence_path.exists():
            try:
                with open(self.persistence_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._value_weights = data.get("value_weights", [0.5] * 6)
                self._total_updates = data.get("total_updates", 0)
                self._total_reward = data.get("total_reward", 0.0)

                for phase, a_data in data.get("attractors", {}).items():
                    if phase in self._attractors:
                        self._attractors[phase] = AttractorState.from_dict(a_data)

                logger.info(f"[MetaLearner] 狀態已加載 ({self._total_updates} 次更新)")
            except Exception as e:
                logger.error(f"[MetaLearner] 加載失敗: {e}")
