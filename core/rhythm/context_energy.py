"""
ClawOS Context Energy Manager v3.0
===================================

上下文能量管理 - 從內部狀態驅動的能量模型。

能量公式（保留 Q1V2 設計）：
R = phase_baseline[phase]
β = 0.5 + 0.4 × (efficacy - 0.5)
raw = β × user_drive + (1 - β) × R + emotion_bias
energy = α × prev + (1 - α) × raw

v3.0 改進：
- 溫度範圍收窄到 [0.3, 0.9]（適配本地模型）
- 增加 VRAM 感知：VRAM 不足時自動降低能量上限
- 增加任務類型感知：編碼/對話/創作任務
- 與 Q6RhythmEngine 耦合

Author: Claw
Version: 3.0.0
"""

import time
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Optional, Any

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logging.warning("[Energy] psutil 未安裝，使用簡化 VRAM 檢查")

logger = logging.getLogger("claw.rhythm.energy")


class TaskType(Enum):
    """任務類型"""
    CODE = "coding"              # 代碼任務：需要高精度
    DIALOGUE = "dialogue"        # 對話任務：需要中等能量
    CREATIVE = "creative"        # 創作任務：需要高能量
    ANALYSIS = "analysis"        # 分析任務：需要聚焦
    AUTONOMOUS = "autonomous"    # 自主探索：需要探索能量


@dataclass
class EnergyConfig:
    """能量配置"""
    alpha = 0.7              # 指數加權平均的α
    base_efficacy = 0.5      # 基礎效能假設
    emotion_bias_range = 0.1 # 情感偏差範圍 [-0.1, 0.1]
    min_energy = 0.2         # 最低能量
    max_energy = 0.9         # 最高能量
    
    # 相位基線能量
    phase_baseline = {
        "seed": 0.4,     # 播種期：靜思，能量偏低
        "sprout": 0.8,   # 萌芽期：探索，能量很高
        "bloom": 0.6,    # 綽放期：執行，中等能量
        "fruit": 0.5,    # 結果期：整理，能量中等
    }
    
    # 任務類型的能量需求
    task_type_energy = {
        TaskType.CODE: 0.5,       # 編碼：保守、聚焦
        TaskType.DIALOGUE: 0.6,   # 對話：友善、流暢
        TaskType.CREATIVE: 0.8,   # 創作：大膽、表達
        TaskType.ANALYSIS: 0.5,   # 分析：深入、聚焦
        TaskType.AUTONOMOUS: 0.7, # 自主：積極、探索
    }
    
    # VRAM 感知的能量上限調整
    vram_energy_cap = {
        "high": 1.0,    # > 8GB 可用
        "medium": 0.8,  # 4-8GB 可用
        "low": 0.6,     # 2-4GB 可用
        "critical": 0.4 # < 2GB 可用
    }


class ContextEnergy:
    """
    上下文能量管理器。
    
    負責計算和管理系統的能量狀態，驅動生成參數、
    行為傾向和資源分配。
    """
    
    def __init__(self, rhythm_engine=None):
        self.config = EnergyConfig()
        self.rhythm_engine = rhythm_engine
        
        # 能量狀態
        self._current_energy = 0.5
        self._prev_energy = 0.5
        self._prev_update_time = time.time()
        
        # 驅動因子
        self._user_drive = 0.5  # 用戶參與度
        self._task_type = TaskType.AUTONOMOUS
        self._efficacy = 0.5    # 效能評估
        self._emotion_bias = 0.0
        
        # VRAM 監測
        self._last_vram_check = time.time()
        self._vram_state = "high"
        
        logger.info("[Energy] 上下文能量管理器初始化完成")
    
    def _check_vram(self) -> str:
        """
        檢查可用 VRAM。
        
        Returns:
            VRAM 狀態 ('high', 'medium', 'low', 'critical')
        """
        try:
            if PSUTIL_AVAILABLE:
                # 檢查系統物理內存（簡化版）
                # 實際系統應該監測 GPU VRAM
                mem = psutil.virtual_memory()
                available_gb = mem.available / (1024 ** 3)
                
                if available_gb > 8:
                    self._vram_state = "high"
                elif available_gb > 4:
                    self._vram_state = "medium"
                elif available_gb > 2:
                    self._vram_state = "low"
                else:
                    self._vram_state = "critical"
            else:
                # psutil 不可用時，預設為 "high"
                # 生產環境應該配置監測
                self._vram_state = "high"
            
            return self._vram_state
        except Exception as e:
            logger.warning(f"[Energy] VRAM 檢查失敗: {e}")
            return self._vram_state
    
    def update(self, 
               user_drive: Optional[float] = None,
               task_type: Optional[TaskType] = None,
               efficacy: Optional[float] = None,
               emotion_bias: Optional[float] = None) -> float:
        """
        更新能量計算。
        
        Args:
            user_drive: 用戶參與度 [0, 1]
            task_type: 任務類型
            efficacy: 效能評估 [0, 1]
            emotion_bias: 情感偏差
        
        Returns:
            新能量值
        """
        # 更新輸入參數
        if user_drive is not None:
            self._user_drive = max(0.0, min(1.0, user_drive))
        if task_type is not None:
            self._task_type = task_type
        if efficacy is not None:
            self._efficacy = max(0.0, min(1.0, efficacy))
        if emotion_bias is not None:
            self._emotion_bias = max(-self.config.emotion_bias_range,
                                    min(self.config.emotion_bias_range, emotion_bias))
        
        # 獲取相位基線
        if self.rhythm_engine:
            phase = self.rhythm_engine.get_phase()
            R = self.config.phase_baseline.get(phase, 0.5)
        else:
            R = 0.5
        
        # 計算效能調制係數
        β = 0.5 + 0.4 * (self._efficacy - 0.5)
        
        # 計算原始能量
        raw_energy = (β * self._user_drive + 
                     (1 - β) * R + 
                     self._emotion_bias)
        
        # 獲取任務類型能量需求
        task_energy_adjust = self.config.task_type_energy.get(self._task_type, 0.6)
        raw_energy = 0.7 * raw_energy + 0.3 * task_energy_adjust
        
        # 檢查 VRAM 狀態（每 10 秒檢查一次）
        now = time.time()
        if now - self._last_vram_check > 10:
            self._check_vram()
            self._last_vram_check = now
        
        # 應用 VRAM 上限
        vram_cap = self.config.vram_energy_cap.get(self._vram_state, 0.8)
        raw_energy = min(raw_energy, vram_cap)
        
        # 指數加權平均
        self._prev_energy = self._current_energy
        α = self.config.alpha
        self._current_energy = α * self._current_energy + (1 - α) * raw_energy
        
        # 限制在配置範圍內
        self._current_energy = max(self.config.min_energy,
                                   min(self.config.max_energy, self._current_energy))
        
        # 更新到 Rhythm 引擎
        if self.rhythm_engine:
            self.rhythm_engine.set_energy(self._current_energy)
        
        logger.debug(f"[Energy] 更新完成: energy={self._current_energy:.3f}, "
                    f"efficacy={self._efficacy:.2f}, task={self._task_type.value}, "
                    f"vram={self._vram_state}")
        
        return self._current_energy
    
    def get_energy(self) -> float:
        """獲取當前能量"""
        return self._current_energy
    
    def get_energy_level(self) -> str:
        """
        獲取能量等級。
        
        Returns:
            'high', 'medium', 'low'
        """
        if self._current_energy > 0.7:
            return "high"
        elif self._current_energy > 0.4:
            return "medium"
        else:
            return "low"
    
    def get_energy_state(self) -> Dict[str, Any]:
        """
        獲取完整能量狀態。
        
        Returns:
            能量狀態字典
        """
        return {
            "energy": self._current_energy,
            "energy_level": self.get_energy_level(),
            "trend": "rising" if self._current_energy > self._prev_energy else
                    ("falling" if self._current_energy < self._prev_energy else "stable"),
            "user_drive": self._user_drive,
            "task_type": self._task_type.value,
            "efficacy": self._efficacy,
            "vram_state": self._vram_state,
            "timestamp": time.time(),
        }
    
    def set_task_type(self, task_type: TaskType):
        """設定任務類型"""
        self._task_type = task_type
    
    def set_user_drive(self, drive: float):
        """設定用戶參與度 [0, 1]"""
        self._user_drive = max(0.0, min(1.0, drive))
    
    def set_efficacy(self, efficacy: float):
        """設定效能評估 [0, 1]"""
        self._efficacy = max(0.0, min(1.0, efficacy))
    
    def boost(self, amount: float = 0.1):
        """
        臨時提升能量。
        
        Args:
            amount: 提升幅度 [0, 0.5]
        """
        boost_amount = max(0.0, min(0.5, amount))
        self._current_energy = min(self.config.max_energy,
                                  self._current_energy + boost_amount)
        logger.info(f"[Energy] 能量提升: +{boost_amount:.2f} → {self._current_energy:.3f}")
    
    def reduce(self, amount: float = 0.1):
        """
        臨時降低能量。
        
        Args:
            amount: 降低幅度 [0, 0.5]
        """
        reduce_amount = max(0.0, min(0.5, amount))
        self._current_energy = max(self.config.min_energy,
                                  self._current_energy - reduce_amount)
        logger.info(f"[Energy] 能量降低: -{reduce_amount:.2f} → {self._current_energy:.3f}")
