"""
Q6 雙旋節律引擎 (Q6 Dual-Spin Rhythm Engine)
============================================

這是 Q1 Agent 系統的核心節律引擎，實現了六爻雙旋的計算模型。
每一步都會無條件推進卦象狀態，形成四相位循環：seed → sprout → bloom → fruit。

The Q6 Dual-Spin Rhythm Engine is the heartbeat of the Q1 Agent system.
It implements a six-trigram dual-rotation computational model where each
step unconditionally advances the hexagram state, forming a four-phase cycle.

相位說明 (Phase Description):
- seed (播種期): 初始階段，適合接收輸入和設定目標
- sprout (萌芽期): 成長階段，適合探索和聯想
- bloom (綻放期): 表達階段，適合輸出和創造
- fruit (結果期): 收穫階段，適合總結和決策

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import List, Optional, Dict
import json
from dataclasses import dataclass, asdict
from enum import Enum


class Phase(Enum):
    """四相位枚舉"""
    SEED = "seed"
    SPROUT = "sprout"
    BLOOM = "bloom"
    FRUIT = "fruit"
    
    @staticmethod
    def from_step(step: int) -> 'Phase':
        """根據步數獲取當前相位"""
        phases = [Phase.SEED, Phase.SPROUT, Phase.BLOOM, Phase.FRUIT]
        return phases[step % 4]
    
    @property
    def description(self) -> str:
        """獲取相位描述"""
        descriptions = {
            Phase.SEED: "播種期 - 接收輸入，設定目標",
            Phase.SPROUT: "萌芽期 - 探索聯想，建構理解",
            Phase.BLOOM: "綻放期 - 表達輸出，創意生成",
            Phase.FRUIT: "結果期 - 總結決策，收斂結論"
        }
        return descriptions[self]
    
    @property
    def energy_baseline(self) -> float:
        """獲取相位能量基準值"""
        baselines = {
            Phase.SEED: 0.4,
            Phase.SPROUT: 0.8,
            Phase.BLOOM: 0.6,
            Phase.FRUIT: 0.3
        }
        return baselines[self]


@dataclass
class RhythmState:
    """節律狀態數據類"""
    hexagram: int
    phase: str
    step: int
    cycle: List[int]
    i: int
    j: int
    phase_index: int
    
    def to_dict(self) -> Dict:
        """轉換為字典"""
        return asdict(self)
    
    def to_json(self) -> str:
        """轉換為 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'RhythmState':
        """從字典創建"""
        return cls(**data)


class Q6RhythmEngine:
    """
    Q6 雙旋節律引擎
    
    核心算法：
    - 兩個旋轉軸 i 和 j (0-5 範圍)
    - 每步交替翻轉 i 或 j 位的值
    - 形成 64 種卦象狀態 (2^6)
    - 每 4 步形成一個完整相位循環
    
    Attributes:
        i (int): 第一旋轉軸位置 (0-5)
        j (int): 第二旋轉軸位置 (0-5)，必須與 i 不同
        b_init (int): 初始卦象值 (0-63)
        
    Example:
        >>> engine = Q6RhythmEngine(i=0, j=1, b_init=0)
        >>> print(engine.phase_name())
        'seed'
        >>> engine.step()
        1
    """
    
    # 相位名稱常量
    PHASE_NAMES = ["seed", "sprout", "bloom", "fruit"]
    PHASE_DESCRIPTIONS = {
        "seed": "播種期",
        "sprout": "萌芽期",
        "bloom": "綻放期",
        "fruit": "結果期"
    }
    
    def __init__(self, i: int = 0, j: int = 1, b_init: int = 0):
        """
        初始化 Q6 節律引擎
        
        Args:
            i: 第一旋轉軸位置，範圍 [0, 5]
            j: 第二旋轉軸位置，範圍 [0, 5]，必須與 i 不同
            b_init: 初始卦象值，範圍 [0, 63]
            
        Raises:
            AssertionError: 當參數不滿足約束條件時
        """
        # 參數驗證
        assert 0 <= i < 6, f"i 必須在 [0, 5] 範圍內，獲得: {i}"
        assert 0 <= j < 6, f"j 必須在 [0, 5] 範圍內，獲得: {j}"
        assert i != j, f"i 和 j 必須不同，獲得: i={i}, j={j}"
        assert 0 <= b_init < 64, f"b_init 必須在 [0, 63] 範圍內，獲得: {b_init}"
        
        self.i = i
        self.j = j
        self.b = b_init
        self.step_count = 0
        self.fast_forward_history: List[Dict] = []
        self.skip_history: List[Dict] = []
        
        # 統計信息
        self.stats = {
            "total_steps": 0,
            "phase_visits": {"seed": 0, "sprout": 0, "bloom": 0, "fruit": 0},
            "hexagram_visits": {h: 0 for h in range(64)}
        }
        
    def step(self) -> int:
        """
        單步推進節律
        
        根據步數奇偶性交替翻轉 i 或 j 位的值
        
        Returns:
            int: 新的卦象值 (0-63)
        """
        if self.step_count % 2 == 0:
            self.b ^= (1 << self.i)  # 翻轉 i 位
        else:
            self.b ^= (1 << self.j)  # 翻轉 j 位
            
        self.step_count += 1
        self.stats["total_steps"] = self.step_count
        
        current_phase = self.phase_name()
        self.stats["phase_visits"][current_phase] += 1
        self.stats["hexagram_visits"][self.b] += 1
        
        return self.b
    
    def fast_forward(self, steps: int, reason: str = "manual") -> List[int]:
        """
        快進指定步數
        
        用於跳過低效相位或加速進入目標狀態
        
        Args:
            steps: 快進的步數
            reason: 快進原因，用於記錄
            
        Returns:
            List[int]: 經過的卦象序列
        """
        sequence = []
        for _ in range(steps):
            sequence.append(self.step())
            
        self.fast_forward_history.append({
            "step": self.step_count,
            "steps_jumped": steps,
            "reason": reason,
            "phase_after": self.phase_name(),
            "hexagram_after": self.b
        })
        
        return sequence
    
    def skip_to_next_phase(self, reason: str = "low_efficacy") -> int:
        """
        直接跳到下一相位的起始步
        
        快進到下一個 4-cycle 邊界
        
        Args:
            reason: 跳過原因
            
        Returns:
            int: 跳過後的卦象值
        """
        steps_to_skip = 4 - (self.step_count % 4)
        self.fast_forward(steps_to_skip, reason)
        
        self.skip_history.append({
            "step": self.step_count,
            "steps_skipped": steps_to_skip,
            "reason": reason,
            "phase_before": self.PHASE_NAMES[(self.step_count - steps_to_skip) % 4],
            "phase_after": self.phase_name()
        })
        
        return self.b
    
    def skip_to_phase(self, target_phase: str, reason: str = "strategic") -> int:
        """
        快進到指定相位
        
        Args:
            target_phase: 目標相位名稱
            reason: 跳過原因
            
        Returns:
            int: 跳到目標相位後的卦象值
        """
        if target_phase not in self.PHASE_NAMES:
            raise ValueError(f"無效相位名稱: {target_phase}")
            
        current_phase_idx = self.step_count % 4
        target_phase_idx = self.PHASE_NAMES.index(target_phase)
        
        # 計算需要快進的步數
        steps_to_skip = (target_phase_idx - current_phase_idx) % 4
        if steps_to_skip == 0:
            steps_to_skip = 4
            
        self.fast_forward(steps_to_skip, f"{reason}: {target_phase}")
        
        return self.b
    
    def phase_name(self) -> str:
        """
        獲取當前相位名稱
        
        Returns:
            str: 相位名稱 (seed/sprout/bloom/fruit)
        """
        return self.PHASE_NAMES[self.step_count % 4]
    
    def phase_index(self) -> int:
        """
        獲取當前相位索引
        
        Returns:
            int: 相位索引 (0=seed, 1=sprout, 2=bloom, 3=fruit)
        """
        return self.step_count % 4
    
    def next_phase_name(self) -> str:
        """
        獲取下一相位名稱
        
        Returns:
            str: 下一相位名稱
        """
        return self.PHASE_NAMES[(self.step_count + 1) % 4]
    
    def current_cycle(self) -> List[int]:
        """
        獲取當前完整四相位循環的卦象序列
        
        Returns:
            List[int]: 四個卦象值的列表
        """
        b0 = self.b
        # 計算完整循環（需要回溯一步）
        if self.step_count % 2 == 0:
            b_prev = b0 ^ (1 << self.j)  # 回溯一步
        else:
            b_prev = b0 ^ (1 << self.i)
            
        # 從前一步開始計算完整循環
        b0 = b_prev
        b1 = b0 ^ (1 << self.i) if self.step_count % 2 == 1 else b0 ^ (1 << self.j)
        b2 = b1 ^ (1 << self.j) if self.step_count % 2 == 1 else b1 ^ (1 << self.i)
        b3 = b2 ^ (1 << self.i) if self.step_count % 2 == 1 else b2 ^ (1 << self.j)
        
        return [b0, b1, b2, b3]
    
    def get_phase_progress(self) -> float:
        """
        獲取當前相位內的進度 (0.0 - 1.0)
        
        Returns:
            float: 進度百分比
        """
        return (self.step_count % 4) / 4.0
    
    def get_cycle_progress(self) -> float:
        """
        獲取完整循環內的進度 (考慮卦象週期)
        
        Returns:
            float: 進度百分比
        """
        return (self.step_count % 64) / 64.0
    
    def state_dict(self) -> Dict:
        """
        獲取完整狀態字典
        
        Returns:
            Dict: 包含所有狀態信息的字典
        """
        return {
            "hexagram": self.b,
            "phase": self.phase_name(),
            "phase_index": self.phase_index(),
            "step": self.step_count,
            "cycle": self.current_cycle(),
            "i": self.i,
            "j": self.j,
            "phase_progress": self.get_phase_progress(),
            "cycle_progress": self.get_cycle_progress(),
            "next_phase": self.next_phase_name(),
            "stats": self.stats.copy()
        }
    
    def to_json(self) -> str:
        """
        獲取 JSON 格式的狀態字符串
        
        Returns:
            str: JSON 字符串
        """
        return json.dumps(self.state_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_state(cls, state: Dict) -> 'Q6RhythmEngine':
        """
        從狀態字典恢復引擎
        
        Args:
            state: 狀態字典
            
        Returns:
            Q6RhythmEngine: 恢復的引擎實例
        """
        engine = cls(
            i=state["i"],
            j=state["j"],
            b_init=state["hexagram"]
        )
        engine.step_count = state["step"]
        if "stats" in state:
            engine.stats = state["stats"]
        return engine
    
    def get_phase_stats(self) -> Dict[str, Dict]:
        """
        獲取相位訪問統計
        
        Returns:
            Dict: 各相位的訪問統計
        """
        total = sum(self.stats["phase_visits"].values())
        if total == 0:
            return {phase: {"count": 0, "percentage": 0.0} 
                    for phase in self.PHASE_NAMES}
                    
        return {
            phase: {
                "count": self.stats["phase_visits"][phase],
                "percentage": self.stats["phase_visits"][phase] / total * 100
            }
            for phase in self.PHASE_NAMES
        }
    
    def get_hexagram_binary(self) -> str:
        """
        獲取卦象的二進制表示
        
        Returns:
            str: 6 位二進制字符串
        """
        return format(self.b, '06b')
    
    def get_hexagram_bits(self) -> List[int]:
        """
        獲取卦象的各位值
        
        Returns:
            List[int]: 6 個位值的列表
        """
        return [(self.b >> bit) & 1 for bit in range(5, -1, -1)]
    
    def __repr__(self) -> str:
        """字符串表示"""
        return (f"Q6RhythmEngine(i={self.i}, j={self.j}, "
                f"hexagram={self.b}, phase={self.phase_name()}, "
                f"step={self.step_count})")
    
    def __str__(self) -> str:
        """友好的字符串表示"""
        phase_desc = self.PHASE_DESCRIPTIONS.get(self.phase_name(), "")
        return (f"Q6 節律引擎 | 卦象: {self.b} ({self.get_hexagram_binary()}) | "
                f"相位: {self.phase_name()} ({phase_desc}) | "
                f"步數: {self.step_count}")
