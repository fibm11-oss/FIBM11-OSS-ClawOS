"""
ClawOS Phase Efficacy Tracker v3.0
===================================

相位效能追蹤器 —— 追蹤每個相位下的效能表現，
為 HybridScheduler 提供效能下降檢測（DEFICIT 觸發）。

設計理念：
- Reflector 每次反思後，將 accuracy + efficiency 寫入此追蹤器
- 每個相位獨立跟蹤，因為不同相位的表現基準不同
- 效能明顯下降時觸發 DEFICIT 信號

Author: Claw
Version: 3.0.0
"""

import json
import logging
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import deque

logger = logging.getLogger("claw.learning.phase_efficacy")


@dataclass
class PhaseEfficacyRecord:
    """單次效能記錄"""
    phase: str
    accuracy: float       # 0-1
    efficiency: float     # 0-1
    timestamp: float = field(default_factory=time.time)
    goal: str = ""
    plan_id: str = ""

    @property
    def score(self) -> float:
        """綜合得分"""
        return 0.5 * self.accuracy + 0.5 * self.efficiency

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "accuracy": self.accuracy,
            "efficiency": self.efficiency,
            "timestamp": self.timestamp,
            "goal": self.goal,
            "plan_id": self.plan_id,
        }


class PhaseEfficacyTracker:
    """
    相位效能追蹤器。

    功能：
    - 記錄各相位的效能
    - 檢測效能下降
    - 為 DEFICIT 觸發提供判斷依據
    """

    def __init__(self, window_size: int = 50, persistence_path: str = "./memory/learning/efficacy.json"):
        self.window_size = window_size
        self.persistence_path = Path(persistence_path)
        self.persistence_path.parent.mkdir(parents=True, exist_ok=True)

        # 相位效能記錄
        self._records: Dict[str, deque] = {
            "seed": deque(maxlen=window_size),
            "sprout": deque(maxlen=window_size),
            "bloom": deque(maxlen=window_size),
            "fruit": deque(maxlen=window_size),
        }

        # 訓練後效能基準線
        self._baselines: Dict[str, float] = {
            "seed": 0.5, "sprout": 0.5,
            "bloom": 0.5, "fruit": 0.5,
        }

        # 訓練後效能記錄（檢測 DEFICIT）
        self._post_training_efficacy: List[float] = []

        # 全局記錄
        self._all_records: List[PhaseEfficacyRecord] = []
        self._total_count = 0

        self._load()
        logger.info(f"[EfficacyTracker] 初始化 (window={window_size})")

    def record(self, phase: str, accuracy: float, efficiency: float,
               goal: str = "", plan_id: str = "") -> PhaseEfficacyRecord:
        """記錄一次效能。"""
        record = PhaseEfficacyRecord(
            phase=phase,
            accuracy=accuracy,
            efficiency=efficiency,
            goal=goal,
            plan_id=plan_id,
        )

        if phase in self._records:
            self._records[phase].append(record)

        self._all_records.append(record)
        self._total_count += 1

        # 只保留最近 window_size * 4 條全局記錄
        if len(self._all_records) > self.window_size * 4:
            self._all_records = self._all_records[-self.window_size * 4:]

        logger.debug(
            f"[EfficacyTracker] 記錄: phase={phase}, "
            f"acc={accuracy:.2f}, eff={efficiency:.2f}, score={record.score:.2f}"
        )
        return record

    def get_phase_average(self, phase: str, n_recent: int = 10) -> float:
        """獲取某相位的最近 n 次平均效能。"""
        records = self._records.get(phase, deque())
        if not records:
            return self._baselines.get(phase, 0.5)

        recent = list(records)[-n_recent:]
        return sum(r.score for r in recent) / len(recent)

    def get_global_average(self, n_recent: int = 20) -> float:
        """獲取全局最近 n 次平均效能。"""
        recent = self._all_records[-n_recent:]
        if not recent:
            return 0.5
        return sum(r.score for r in recent) / len(recent)

    def set_baseline(self):
        """將當前平均效能設為基準線（訓練完成後調用）。"""
        for phase in self._records:
            avg = self.get_phase_average(phase)
            if avg > 0:
                self._baselines[phase] = avg
        self._post_training_efficacy.append(self.get_global_average())

        # 保留最近 5 次訓練後的效能
        if len(self._post_training_efficacy) > 5:
            self._post_training_efficacy = self._post_training_efficacy[-5:]

        logger.info(f"[EfficacyTracker] 基準線已更新: {self._baselines}")

    def detect_deficit(self, threshold: float = 0.15, recent_n: int = 10) -> Optional[Dict[str, Any]]:
        """
        檢測效能是否明顯下降。

        策略：
        - 對比當前各相位平均 vs 基準線
        - 如果任一相位下降超過 threshold，返回 warning
        - 多相位下降時嚴重性更高

        Returns:
            {'deficit': True, 'details': {...}} or None
        """
        deficits = {}
        total_deficit = 0.0

        for phase, baseline in self._baselines.items():
            current_avg = self.get_phase_average(phase, recent_n)
            drop = baseline - current_avg

            if drop > threshold:
                deficits[phase] = {
                    "baseline": baseline,
                    "current": current_avg,
                    "drop": drop,
                }
                total_deficit += drop

        if deficits:
            severity = "high" if len(deficits) >= 3 else ("medium" if len(deficits) >= 2 else "low")
            logger.warning(
                f"[EfficacyTracker] 效能下降檢測: {len(deficits)} 個相位, "
                f"嚴重度={severity}, 總下降={total_deficit:.3f}"
            )
            return {
                "deficit": True,
                "severity": severity,
                "total_deficit": total_deficit,
                "details": deficits,
            }

        return None

    def get_trend(self, n_samples: int = 5) -> str:
        """獲取效能趨勢：rising/falling/stable。"""
        if len(self._post_training_efficacy) < n_samples:
            return "stable"

        recent = self._post_training_efficacy[-n_samples:]
        if len(recent) < 2:
            return "stable"

        diff = recent[-1] - recent[0]
        if diff > 0.05:
            return "rising"
        elif diff < -0.05:
            return "falling"
        return "stable"

    def get_status(self) -> Dict[str, Any]:
        """獲取完整狀態。"""
        return {
            "phases": {
                phase: self.get_phase_average(phase) for phase in self._records
            },
            "baselines": dict(self._baselines),
            "global_avg": self.get_global_average(),
            "trend": self.get_trend(),
            "total_records": self._total_count,
            "deficit": self.detect_deficit(),
        }

    def save(self):
        """持久化效能數據。"""
        try:
            data = {
                "baselines": self._baselines,
                "post_training_efficacy": self._post_training_efficacy,
                "total_count": self._total_count,
                "recent_records": [
                    r.to_dict() for r in self._all_records[-100:]
                ],
                "timestamp": datetime.now().isoformat(),
            }
            with open(self.persistence_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug(f"[EfficacyTracker] 已保存到 {self.persistence_path}")
        except Exception as e:
            logger.error(f"[EfficacyTracker] 保存失敗: {e}")

    def _load(self):
        """加載持久化數據。"""
        if self.persistence_path.exists():
            try:
                with open(self.persistence_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._baselines = data.get("baselines", self._baselines)
                self._post_training_efficacy = data.get("post_training_efficacy", [])
                self._total_count = data.get("total_count", 0)
                logger.info(f"[EfficacyTracker] 已加載 {self._total_count} 條記錄")
            except Exception as e:
                logger.error(f"[EfficacyTracker] 加載失敗: {e}")
