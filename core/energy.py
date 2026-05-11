"""
上下文能量管理模組 (Context Energy Management Module)
====================================================

負責計算和管理 Q1 Agent 的上下文能量狀態。
能量值影響生成溫度、top_p 等參數，以及對話風格。

This module is responsible for calculating and managing the context energy state
of the Q1 Agent. The energy value affects generation parameters like temperature
and top_p, as well as conversational style.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Dict, Optional, List, Tuple
import re
from dataclasses import dataclass


@dataclass
class EnergyState:
    """能量狀態數據類"""
    value: float  # 當前能量值 (0.0-1.0)
    level: str  # 能量級別描述
    trend: str  # 趨勢描述
    sources: Dict[str, float]  # 能量來源分解
    
    def to_dict(self) -> Dict:
        return {
            "value": self.value,
            "level": self.level,
            "trend": self.trend,
            "sources": self.sources
        }


class ContextEnergy:
    """
    上下文能量管理器
    
    能量計算考慮：
    - 用戶驅動力 (user_drive)
    - 當前相位基準值
    - 元認知效能反饋
    - 用戶情感偏置
    
    Attributes:
        alpha: 能量平滑因子，決定歷史能量的權重
        base_levels: 各相位的能量基準值
    """
    
    PHASE_BASELINES = {
        "seed": 0.4,
        "sprout": 0.8,
        "bloom": 0.6,
        "fruit": 0.3
    }
    
    LEVEL_DESCRIPTIONS = {
        "high": "充沛",
        "medium": "平穩",
        "low": "低沉"
    }
    
    GUIDANCE_TEMPLATES = {
        "high": "可以展開詳細論述，深入探討話題",
        "medium": "保持正常回應節奏",
        "low": "回應宜簡潔，適時提問以節省能量"
    }
    
    def __init__(self, alpha: float = 0.7):
        """
        初始化能量管理器
        
        Args:
            alpha: 平滑因子，範圍 [0, 1]，越高表示歷史影響越大
        """
        assert 0.0 <= alpha <= 1.0, f"alpha 必須在 [0, 1] 範圍內，獲得: {alpha}"
        
        self.alpha = alpha
        self.value = 0.5  # 初始能量
        self.history: List[float] = [0.5]
        self.emotion_bias = 0.0  # 情感偏置 (-0.3 到 0.3)
        self.base_levels = self.PHASE_BASELINES.copy()
        
        # 能量來源追蹤
        self._sources = {
            "user_drive": 0.0,
            "phase_baseline": 0.4,
            "efficacy_feedback": 0.0,
            "emotion_bias": 0.0
        }
        
    def update(
        self,
        user_drive: float,
        phase: str,
        monitor_efficacy: Dict[str, float]
    ) -> float:
        """
        更新能量值
        
        能量計算公式：
        R = phase_baseline[phase]
        β = 0.5 + 0.4 * (efficacy - 0.5)  # 基於效能調整
        raw = β * user_drive + (1 - β) * R + emotion_bias
        energy = α * prev_energy + (1 - α) * raw
        
        Args:
            user_drive: 用戶驅動力 (0.0-1.0)
            phase: 當前相位
            monitor_efficacy: 元認知效能數據
            
        Returns:
            float: 更新後的能量值
        """
        # 獲取相位基準
        R = self.base_levels.get(phase, 0.5)
        
        # 計算效能調整因子
        current_efficacy = monitor_efficacy.get(phase, 0.5)
        beta = 0.5 + 0.4 * (current_efficacy - 0.5)
        beta = max(0.1, min(0.9, beta))  # 限制範圍
        
        # 計算原始能量
        raw = beta * user_drive + (1 - beta) * R
        raw += self.emotion_bias
        
        # 指數移動平均
        self.value = self.alpha * self.value + (1 - self.alpha) * raw
        self.value = max(0.0, min(1.0, self.value))
        
        # 更新歷史和來源
        self.history.append(self.value)
        if len(self.history) > 100:
            self.history = self.history[-100:]
            
        self._sources = {
            "user_drive": user_drive,
            "phase_baseline": R,
            "efficacy_feedback": current_efficacy,
            "emotion_bias": self.emotion_bias
        }
        
        return self.value
    
    def adjust_emotion_bias(self, sentiment_score: float) -> None:
        """
        根據用戶情感調整偏置
        
        Args:
            sentiment_score: 情感分數 (-1.0 到 1.0)
        """
        # 限制範圍並映射到偏置
        sentiment_score = max(-1.0, min(1.0, sentiment_score))
        self.emotion_bias = sentiment_score * 0.15  # 最大影響 15%
    
    def get_level(self) -> str:
        """
        獲取能量級別描述
        
        Returns:
            str: 能量級別 (high/medium/low)
        """
        if self.value >= 0.7:
            return "high"
        elif self.value >= 0.3:
            return "medium"
        else:
            return "low"
    
    def get_trend(self, window: int = 5) -> str:
        """
        獲取能量趨勢
        
        Args:
            window: 窗口大小
            
        Returns:
            str: 趨勢描述 (rising/falling/stable)
        """
        if len(self.history) < window:
            return "stable"
            
        recent = self.history[-window:]
        older = self.history[-window*2:-window] if len(self.history) >= window*2 else recent
        
        if not older:
            return "stable"
            
        recent_avg = sum(recent) / len(recent)
        older_avg = sum(older) / len(older)
        
        diff = recent_avg - older_avg
        if diff > 0.05:
            return "rising"
        elif diff < -0.05:
            return "falling"
        else:
            return "stable"
    
    def get_guidance(self) -> str:
        """
        獲取能量引導建議
        
        Returns:
            str: 基於當前能量的行為建議
        """
        level = self.get_level()
        return self.GUIDANCE_TEMPLATES.get(level, "保持正常回應")
    
    def get_gen_params(self) -> Dict[str, float]:
        """
        獲取生成參數
        
        能量越高，溫度越高，top_p 越大，鼓勵多樣性輸出
        
        Returns:
            Dict: 包含溫度和 top_p 的字典
        """
        # 溫度：能量高時增加創造性，低時保持確定性
        temperature = 0.5 + 0.5 * self.value
        temperature = max(0.3, min(1.2, temperature))
        
        # top_p：能量高時擴展採樣空間
        top_p = 0.8 + 0.2 * self.value
        top_p = max(0.5, min(0.95, top_p))
        
        # frequency_penalty 和 presence_penalty
        # 能量高時輕微降低重複懲罰
        frequency_penalty = 0.5 - 0.3 * self.value
        presence_penalty = 0.3 - 0.2 * self.value
        
        return {
            "temperature": temperature,
            "top_p": top_p,
            "frequency_penalty": max(0.0, frequency_penalty),
            "presence_penalty": max(0.0, presence_penalty)
        }
    
    def get_state(self) -> EnergyState:
        """
        獲取完整能量狀態
        
        Returns:
            EnergyState: 能量狀態對象
        """
        return EnergyState(
            value=self.value,
            level=self.LEVEL_DESCRIPTIONS.get(self.get_level(), "未知"),
            trend=self.get_trend(),
            sources=self._sources.copy()
        )
    
    def reset(self) -> None:
        """重置能量狀態"""
        self.value = 0.5
        self.history = [0.5]
        self.emotion_bias = 0.0
        self._sources = {
            "user_drive": 0.0,
            "phase_baseline": 0.4,
            "efficacy_feedback": 0.0,
            "emotion_bias": 0.0
        }
    
    def __repr__(self) -> str:
        return f"ContextEnergy(value={self.value:.3f}, level={self.get_level()}, trend={self.get_trend()})"


def compute_user_drive(user_input: str) -> float:
    """
    計算用戶驅動力
    
    驅動力評估因素：
    - 輸入長度（複雜度指標）
    - 問號和感嘆號數量（活躍度指標）
    
    Args:
        user_input: 用戶輸入文本
        
    Returns:
        float: 驅動力值 (0.0-1.0)
    """
    if not user_input:
        return 0.3
        
    # 長度因素
    length = len(user_input)
    len_factor = min(length / 200, 1.0)
    
    # 標點因素
    punct_count = user_input.count('?') + user_input.count('！') + \
                  user_input.count('!') + user_input.count('？')
    punct_factor = min(punct_count * 0.15, 1.0)
    
    # 多行因素
    line_count = user_input.count('\n') + 1
    line_factor = min(line_count / 5, 1.0) * 0.2
    
    # 綜合計算
    drive = 0.5 * len_factor + 0.35 * punct_factor + 0.15 * line_factor
    return max(0.1, min(1.0, drive))


def analyze_sentiment(text: str) -> float:
    """
    簡易情感分析
    
    基於關鍵詞匹配計算情感傾向
    
    Args:
        text: 輸入文本
        
    Returns:
        float: 情感分數 (-1.0 消極 到 1.0 積極)
    """
    if not text:
        return 0.0
        
    # 積極關鍵詞
    positive_words = [
        "好", "棒", "喜歡", "感謝", "不錯", "哈哈", "😊", "👍",
        "完美", "優秀", "厲害", "讚", "太棒了", "謝謝", "好的",
        "厲害", "期待", "有道理", "明白了", "清楚了"
    ]
    
    # 消極關鍵詞
    negative_words = [
        "不好", "失望", "生氣", "討厭", "爛", "😠", "👎",
        "糟糕", "差勁", "無語", "無聊", "不行", "不喜歡",
        "錯誤", "問題", "麻煩", "困惑", "不懂", "怎麼辦"
    ]
    
    # 強度關鍵詞
    intensifiers = ["非常", "特別", "超", "極", "真的", "太"]
    
    score = 0.0
    text_lower = text.lower()
    
    for word in positive_words:
        if word in text:
            # 檢查強度修飾
            is_intensified = any(intens in text for intens in intensifiers)
            weight = 1.5 if is_intensified else 1.0
            score += 0.2 * weight
            
    for word in negative_words:
        if word in text:
            is_intensified = any(intens in text for intens in intensifiers)
            weight = 1.5 if is_intensified else 1.0
            score -= 0.2 * weight
            
    # 限制範圍
    return max(-1.0, min(1.0, score))


def compute_urgency(user_input: str) -> float:
    """
    計算緊急程度
    
    Args:
        user_input: 用戶輸入
        
    Returns:
        float: 緊急程度 (0.0-1.0)
    """
    urgent_keywords = [
        "緊急", "快", "馬上", "儘快", "立即", "現在",
        "著急", "急", "趕緊", "火速", "刻不容緩"
    ]
    
    question_indicators = ["怎麼辦", "如何解決", "求助", "幫幫我"]
    
    score = 0.0
    
    for keyword in urgent_keywords:
        if keyword in user_input:
            score += 0.25
            
    for indicator in question_indicators:
        if indicator in user_input:
            score += 0.3
            
    return max(0.0, min(1.0, score))


def compute_complexity(user_input: str) -> str:
    """
    計算輸入複雜度
    
    Args:
        user_input: 用戶輸入
        
    Returns:
        str: 複雜度等級 (simple/medium/complex)
    """
    word_count = len(user_input)
    
    # 技術術語檢測
    tech_terms = [
        "代碼", "程序", "系統", "算法", "數據庫", "API",
        "服務器", "客戶端", "架構", "部署", "調試", "測試",
        "機器學習", "深度學習", "神經網絡", "模型", "訓練"
    ]
    
    tech_count = sum(1 for term in tech_terms if term in user_input)
    
    if word_count < 20 and tech_count < 2:
        return "simple"
    elif word_count < 100 and tech_count < 5:
        return "medium"
    else:
        return "complex"
