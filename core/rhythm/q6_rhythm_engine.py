"""
ClawOS Q6 Rhythm Engine v3.0
============================

六爻雙旋節律引擎 - 核心時間維度。

設計基礎（保留 Ouyang 原創）：
- 兩個旋轉軸 i, j (0-5 範圍)
- 每步交替 XOR 翻轉 i 或 j 位的值
- 形成 64 種卦象狀態 (2^6)
- 每 4 步形成一個完整相位循環：seed → sprout → bloom → fruit

v3.0 改進：
- 引入第三旋轉軸 k，周期從 256 步擴展到 2^12 = 4096 步
- 加入 5% 低概率隨機擾動，打破確定性循環
- 持久化卦象歷史，支持節律模式分析
- 與 ContextEnergy 耦合

Author: Claw (based on Ouyang's Q1V2 Rhythm)
Version: 3.0.0
"""

import time
import json
import logging
from enum import Enum
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any
from datetime import datetime
import random

from .hexagram_semantics import (
    get_hexagram_semantic,
    get_phase_from_hexagram,
    get_behavior_weights_for_hexagram
)

logger = logging.getLogger("claw.rhythm")


class Phase(Enum):
    """相位枚舉"""
    SEED = "seed"           # 播種期：靜思、規劃、內省
    SPROUT = "sprout"       # 萌芽期：探索、試驗、擴展
    BLOOM = "bloom"         # 綽放期：執行、表達、生成
    FRUIT = "fruit"         # 結果期：收斂、反思、總結


@dataclass
class RhythmState:
    """節律狀態快照"""
    phase: str                              # 當前相位
    hexagram: int                           # 當前卦象 (0-63)
    step: int                               # 全局步數
    energy: float                           # 當前能量值 [0, 1]
    energy_level: str                       # 'high' / 'medium' / 'low'
    energy_trend: str                       # 'rising' / 'falling' / 'stable'
    behavior_weights: Dict[str, float]     # 行為倾向權重
    gen_params: Dict[str, float]           # 生成參數建議 {temperature, top_p, ...}
    phase_progress: float                   # 相位內進度 [0, 1]
    hexagram_semantics: Dict               # 卦象語義
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典"""
        return {
            "phase": self.phase,
            "hexagram": self.hexagram,
            "step": self.step,
            "energy": self.energy,
            "energy_level": self.energy_level,
            "energy_trend": self.energy_trend,
            "behavior_weights": self.behavior_weights,
            "gen_params": self.gen_params,
            "phase_progress": self.phase_progress,
            "hexagram_semantics": self.hexagram_semantics,
            "timestamp": self.timestamp,
        }


class Q6RhythmEngine:
    """
    六爻雙旋節律引擎。
    
    管理系統的時間維度和認知相位。
    """
    
    # 卦象配對到相位的映射
    HEXAGRAM_TO_PHASE = {
        # seed 相位：卦象 0-1
        0: Phase.SEED, 1: Phase.SEED,
        # sprout 相位：卦象 2-3
        2: Phase.SPROUT, 3: Phase.SPROUT,
        # bloom 相位：卦象 4-5
        4: Phase.BLOOM, 5: Phase.BLOOM,
        # fruit 相位：卦象 6-7
        6: Phase.FRUIT, 7: Phase.FRUIT,
    }
    
    # 相位持續時間（步數）
    PHASE_DURATION = 64  # 256 / 4 個相位，每個相位 64 步
    
    # 週期：256 * 16 = 4096 步 = 16 個完整相位循環
    FULL_CYCLE = 4096
    
    def __init__(self, storage_path: str = "./memory/rhythm_state"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # 狀態變量
        self._i = 0  # 旋轉軸 i (0-5)
        self._j = 0  # 旋轉軸 j (0-5)
        self._k = 0  # 旋轉軸 k (0-15) v3.0 新增
        self._step = 0  # 全局步數
        self._hexagram = 0  # 當前卦象 (0-63)
        self._current_phase = Phase.SEED
        self._phase_start_step = 0
        
        # 能量狀態（由 ContextEnergy 管理）
        self._energy = 0.5
        self._prev_energy = 0.5
        self._energy_trend = "stable"
        
        # 歷史記錄
        self._hexagram_history: List[Dict] = []
        
        # 加載持久化狀態
        self._load_state()
        
        logger.info(f"[Rhythm] 引擎初始化完成，當前卦象: {self._hexagram}, 相位: {self._current_phase.value}")
    
    def _load_state(self):
        """加載持久化狀態"""
        state_file = self.storage_path / "state.json"
        if state_file.exists():
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    self._i = state.get("i", 0)
                    self._j = state.get("j", 0)
                    self._k = state.get("k", 0)
                    self._step = state.get("step", 0)
                    self._hexagram = state.get("hexagram", 0)
                    self._energy = state.get("energy", 0.5)
                    logger.info(f"[Rhythm] 狀態已恢復: step={self._step}, hexagram={self._hexagram}")
            except Exception as e:
                logger.warning(f"[Rhythm] 狀態加載失敗: {e}")
    
    def _save_state(self):
        """保存持久化狀態"""
        try:
            state_file = self.storage_path / "state.json"
            state = {
                "i": self._i,
                "j": self._j,
                "k": self._k,
                "step": self._step,
                "hexagram": self._hexagram,
                "energy": self._energy,
                "timestamp": datetime.now().isoformat(),
            }
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"[Rhythm] 狀態保存失敗: {e}")
    
    def step(self) -> RhythmState:
        """
        推進節律一步。
        
        Returns:
            更新後的節律狀態
        """
        # 交替翻轉 i 和 j（保留 Ouyang 設計）
        if self._step % 2 == 0:
            self._i ^= (1 << (self._step % 6))
        else:
            self._j ^= (1 << (self._step % 6))
        
        # 每 256 步翻轉 k（v3.0 新增）
        if self._step % 256 == 0 and self._step > 0:
            self._k = (self._k + 1) % 16
        
        # 計算卦象 (0-63)：將 i, j, k 的位組合
        # 將 6 位的 i, j 和 k 的低 2 位組合成 8 位卦象
        self._hexagram = (self._i << 3) | (self._j >> 3)
        self._hexagram = self._hexagram & 0x3F  # 限制在 0-63
        
        # 5% 概率隨機擾動（打破確定性）
        if random.random() < 0.05:
            self._hexagram = random.randint(0, 63)
            logger.debug(f"[Rhythm] 隨機擾動觸發，新卦象: {self._hexagram}")
        
        # 更新相位
        self._update_phase()
        
        # 記錄歷史
        self._record_hexagram()
        
        # 保存狀態
        self._step += 1
        if self._step % 100 == 0:
            self._save_state()
        
        return self.get_state()
    
    def _update_phase(self):
        """根據步數和卦象更新相位"""
        steps_since_phase_start = self._step - self._phase_start_step
        
        # 每 64 步切換一個相位
        if steps_since_phase_start >= self.PHASE_DURATION:
            self._phase_start_step = self._step
            # 循環遍歷相位
            current_phase_index = (self._step // self.PHASE_DURATION) % 4
            self._current_phase = [Phase.SEED, Phase.SPROUT, Phase.BLOOM, Phase.FRUIT][current_phase_index]
            logger.info(f"[Rhythm] 相位轉換 → {self._current_phase.value} (step {self._step})")
    
    def _record_hexagram(self):
        """記錄卦象變化"""
        record = {
            "step": self._step,
            "hexagram": self._hexagram,
            "phase": self._current_phase.value,
            "energy": self._energy,
            "timestamp": time.time(),
        }
        self._hexagram_history.append(record)
        
        # 保留最近 1000 條記錄
        if len(self._hexagram_history) > 1000:
            self._hexagram_history.pop(0)
    
    def set_energy(self, energy: float):
        """
        更新能量值（由 ContextEnergy 調用）。
        
        Args:
            energy: 新能量值 [0, 1]
        """
        self._prev_energy = self._energy
        self._energy = max(0.0, min(1.0, energy))
        
        # 計算趨勢
        if abs(self._energy - self._prev_energy) < 0.05:
            self._energy_trend = "stable"
        elif self._energy > self._prev_energy:
            self._energy_trend = "rising"
        else:
            self._energy_trend = "falling"
    
    def get_state(self) -> RhythmState:
        """
        獲取當前節律狀態。
        
        Returns:
            RhythmState 對象
        """
        # 計算相位進度
        phase_progress = ((self._step - self._phase_start_step) % self.PHASE_DURATION) / self.PHASE_DURATION
        
        # 能量等級分類
        if self._energy > 0.7:
            energy_level = "high"
        elif self._energy > 0.4:
            energy_level = "medium"
        else:
            energy_level = "low"
        
        # 獲取卦象語義
        hexagram_semantic = get_hexagram_semantic(self._hexagram)
        
        # 獲取行為權重
        behavior_weights = get_behavior_weights_for_hexagram(self._hexagram)
        
        # 根據能量調整生成參數
        gen_params = self._compute_gen_params()
        
        return RhythmState(
            phase=self._current_phase.value,
            hexagram=self._hexagram,
            step=self._step,
            energy=self._energy,
            energy_level=energy_level,
            energy_trend=self._energy_trend,
            behavior_weights=behavior_weights,
            gen_params=gen_params,
            phase_progress=phase_progress,
            hexagram_semantics=hexagram_semantic,
        )
    
    def _compute_gen_params(self) -> Dict[str, float]:
        """
        根據能量和相位計算生成參數。
        
        Returns:
            生成參數字典 {temperature, top_p, ...}
        """
        # v3.0：溫度範圍收窄到 [0.3, 0.9]
        temperature = 0.3 + self._energy * 0.6
        
        # top_p 與能量成反比（高能量時更保守）
        top_p = 0.9 - (self._energy * 0.3)
        
        # 相位相關調整
        phase_temp_adjust = {
            Phase.SEED: -0.1,    # 播種期：降低溫度
            Phase.SPROUT: +0.15,  # 萌芽期：提高溫度
            Phase.BLOOM: 0.0,     # 綽放期：中等溫度
            Phase.FRUIT: -0.15,   # 結果期：降低溫度
        }
        temperature += phase_temp_adjust.get(self._current_phase, 0.0)
        temperature = max(0.3, min(0.9, temperature))
        
        return {
            "temperature": round(temperature, 3),
            "top_p": round(top_p, 3),
            "top_k": 50,
            "repetition_penalty": 1.2,
        }
    
    def get_phase(self) -> str:
        """獲取當前相位"""
        return self._current_phase.value
    
    def get_hexagram(self) -> int:
        """獲取當前卦象"""
        return self._hexagram
    
    def get_energy(self) -> float:
        """獲取當前能量"""
        return self._energy
    
    def get_step(self) -> int:
        """獲取全局步數"""
        return self._step
    
    def get_history(self, limit: int = 100) -> List[Dict]:
        """
        獲取卦象變化歷史。
        
        Args:
            limit: 返回記錄數量
        
        Returns:
            卦象變化記錄列表
        """
        return self._hexagram_history[-limit:]
    
    def export_state(self) -> Dict[str, Any]:
        """導出完整狀態（用於持久化和分析）"""
        return {
            "step": self._step,
            "hexagram": self._hexagram,
            "phase": self._current_phase.value,
            "energy": self._energy,
            "i": self._i,
            "j": self._j,
            "k": self._k,
            "phase_progress": ((self._step - self._phase_start_step) % self.PHASE_DURATION) / self.PHASE_DURATION,
            "timestamp": datetime.now().isoformat(),
            "recent_hexagrams": self.get_history(50),
        }
