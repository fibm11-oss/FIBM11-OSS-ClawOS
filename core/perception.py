"""
感知輸入模組 (Perception Input Module)
=======================================

負責處理和解析用戶輸入，提取有意義的特徵。
本模組整合能量計算、情感分析和緊急程度評估。

This module is responsible for processing and parsing user input,
extracting meaningful features. It integrates energy calculation,
sentiment analysis, and urgency assessment.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

import time
from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field
from .rhythm import Q6RhythmEngine
from .energy import compute_user_drive, analyze_sentiment, compute_urgency, compute_complexity


@dataclass
class PerceptionResult:
    """感知結果數據類"""
    content: str  # 原始輸入內容
    timestamp: float  # 時間戳
    rhythm_step: int  # 感知時的節律步數
    rhythm_phase: str  # 感知時的相位
    user_drive: float  # 用戶驅動力
    sentiment: float  # 情感分數 (-1 到 1)
    urgency: float  # 緊急程度 (0 到 1)
    complexity: str  # 複雜度等級
    word_count: int  # 字數統計
    has_question: bool  # 是否包含問題
    language_hint: str  # 語言提示
    
    def to_dict(self) -> Dict:
        return {
            "content": self.content,
            "timestamp": self.timestamp,
            "rhythm_step": self.rhythm_step,
            "rhythm_phase": self.rhythm_phase,
            "user_drive": self.user_drive,
            "sentiment": self.sentiment,
            "urgency": self.urgency,
            "complexity": self.complexity,
            "word_count": self.word_count,
            "has_question": self.has_question,
            "language_hint": self.language_hint
        }


class Q1Perception:
    """
    Q1 感知輸入處理器
    
    負責整合來自用戶輸入的所有信息，為後續處理提供統一視圖。
    
    Attributes:
        rhythm: 節律引擎引用
    """
    
    QUESTION_PATTERNS = [
        r"嗎$", r"呢$", r"啊？", r"？$", r"\?$",
        r"怎麼", r"如何", r"為什麼", r"什麼", r"哪個",
        r"可以嗎", r"好不好", r"是什麼", r"怎樣"
    ]
    
    def __init__(self, rhythm_engine: Q6RhythmEngine):
        """
        初始化感知處理器
        
        Args:
            rhythm_engine: 節律引擎實例
        """
        self.rhythm = rhythm_engine
        self._history: List[PerceptionResult] = []
        
    def perceive(self, raw_input: str) -> PerceptionResult:
        """
        處理感知輸入
        
        整合所有特徵提取和分析步驟
        
        Args:
            raw_input: 原始用戶輸入
            
        Returns:
            PerceptionResult: 完整的感知結果
        """
        # 基本特徵
        timestamp = time.time()
        rhythm_state = self.rhythm.state_dict()
        
        # 計算驅動力
        user_drive = compute_user_drive(raw_input)
        
        # 情感分析
        sentiment = analyze_sentiment(raw_input)
        
        # 緊急程度
        urgency = compute_urgency(raw_input)
        
        # 複雜度評估
        complexity = compute_complexity(raw_input)
        
        # 字數統計
        word_count = len(raw_input.strip())
        
        # 問題檢測
        has_question = self._detect_question(raw_input)
        
        # 語言檢測
        language_hint = self._detect_language(raw_input)
        
        # 構建結果
        result = PerceptionResult(
            content=raw_input,
            timestamp=timestamp,
            rhythm_step=rhythm_state["step"],
            rhythm_phase=rhythm_state["phase"],
            user_drive=user_drive,
            sentiment=sentiment,
            urgency=urgency,
            complexity=complexity,
            word_count=word_count,
            has_question=has_question,
            language_hint=language_hint
        )
        
        # 更新歷史
        self._history.append(result)
        if len(self._history) > 50:
            self._history = self._history[-50:]
            
        return result
    
    def _detect_question(self, text: str) -> bool:
        """檢測是否包含問題"""
        import re
        for pattern in self.QUESTION_PATTERNS:
            if re.search(pattern, text):
                return True
        return False
    
    def _detect_language(self, text: str) -> str:
        """簡單語言檢測"""
        # 繁體中文關鍵詞
        zh_trad_chars = ["們", "為", "與", "這個", "請問", "謝謝", "比較"]
        # 簡體中文關鍵詞
        zh_simp_chars = ["们", "为", "与", "这个", "请问", "谢谢", "比较"]
        # 英文關鍵詞
        en_chars = ["the", "is", "are", "can", "how", "what", "please", "thank"]
        
        trad_count = sum(1 for c in zh_trad_chars if c in text)
        simp_count = sum(1 for c in zh_simp_chars if c in text)
        en_count = sum(1 for c in en_chars if c.lower() in text.lower())
        
        if trad_count > simp_count and trad_count > en_count:
            return "zh-TW"
        elif simp_count > en_count:
            return "zh-CN"
        elif en_count > 0:
            return "en"
        else:
            return "unknown"
    
    def batch_perceive(self, inputs: List[str]) -> List[PerceptionResult]:
        """
        批量處理感知輸入
        
        Args:
            inputs: 輸入列表
            
        Returns:
            List[PerceptionResult]: 感知結果列表
        """
        return [self.perceive(inp) for inp in inputs]
    
    def get_recent_perceptions(self, n: int = 5) -> List[PerceptionResult]:
        """獲取最近的感知記錄"""
        return self._history[-n:]
    
    def get_average_sentiment(self, window: int = 10) -> float:
        """獲取最近平均情感"""
        recent = self._history[-window:]
        if not recent:
            return 0.0
        return sum(p.sentiment for p in recent) / len(recent)
    
    def get_average_drive(self, window: int = 10) -> float:
        """獲取最近平均驅動力"""
        recent = self._history[-window:]
        if not recent:
            return 0.5
        return sum(p.user_drive for p in recent) / len(recent)
