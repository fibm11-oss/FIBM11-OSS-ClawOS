"""
反饋系統模組 (Feedback System Module)
=====================================

負責處理用戶顯式和隱式反饋，更新元認知監控。

This module is responsible for processing user explicit and implicit feedback,
updating the metacognitive monitoring system.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum
import time


class FeedbackType(Enum):
    """反饋類型枚舉"""
    EXPLICIT = "explicit"  # 用戶主動評分
    IMPLICIT = "implicit"  # 根據用戶行為推斷
    TOOL_RESULT = "tool_result"  # 工具調用結果
    AUTO = "auto"  # 自動評估


@dataclass
class FeedbackEntry:
    """反饋條目"""
    step_id: int
    score: float
    feedback_type: str
    timestamp: float
    comment: Optional[str]
    metadata: Dict[str, Any]


class Q1FeedbackProcessor:
    """
    Q1 反饋處理器
    
    負責：
    - 處理顯式用戶反饋（評分、點贊等）
    - 處理隱式反饋（用戶後續行為）
    - 工具調用結果反饋
    - 回溯更新元認知歷史
    
    Attributes:
        monitor: 元認知監控器引用
        memory: 記憶層引用
    """
    
    # 隱式反饋行爲映射
    POSITIVE_ACTIONS = ["追問", "進一步提問", "表達感謝", "持續對話", "肯定回覆"]
    NEGATIVE_ACTIONS = ["無回應", "轉移話題", "表達不滿", "終止對話", "負面回覆"]
    NEUTRAL_ACTIONS = ["簡單回覆", "已讀", "隨意回覆"]
    
    def __init__(self, monitor: Any, memory: Any):
        """
        初始化反饋處理器
        
        Args:
            monitor: 元認知監控器
            memory: 記憶層
        """
        self.monitor = monitor
        self.memory = memory
        self._feedback_buffer: List[FeedbackEntry] = []
        
    def process_explicit_feedback(
        self,
        step_id: int,
        score: float,
        comment: Optional[str] = None
    ) -> None:
        """
        處理用戶顯式反饋
        
        Args:
            step_id: 關聯的步數 ID
            score: 評分 (1-5 或 0.0-1.0)
            comment: 可選評論
        """
        # 標準化評分到 0.0-1.0
        if score > 1.0:
            normalized_score = score / 5.0  # 假設原始為 1-5
        else:
            normalized_score = score
            
        normalized_score = max(0.0, min(1.0, normalized_score))
        
        # 記錄到記憶
        self.memory.record_feedback(
            step_id=step_id,
            score=normalized_score,
            comment=comment,
            feedback_type=FeedbackType.EXPLICIT.value
        )
        
        # 添加到緩衝區
        self._feedback_buffer.append(FeedbackEntry(
            step_id=step_id,
            score=normalized_score,
            feedback_type=FeedbackType.EXPLICIT.value,
            timestamp=time.time(),
            comment=comment,
            metadata={}
        ))
        
        # 回溯更新監控歷史
        self._update_monitor_from_feedback(step_id, normalized_score)
        
    def process_implicit_feedback(
        self,
        step_id: int,
        user_next_action: str
    ) -> None:
        """
        根據用戶後續行爲推斷隱式反饋
        
        Args:
            step_id: 關聯的步數 ID
            user_next_action: 用戶後續行爲描述
        """
        score = self._infer_score_from_action(user_next_action)
        
        # 記錄到記憶
        self.memory.record_feedback(
            step_id=step_id,
            score=score,
            comment=f"implicit:{user_next_action}",
            feedback_type=FeedbackType.IMPLICIT.value
        )
        
        # 回溯更新監控
        self._update_monitor_from_feedback(step_id, score)
        
    def process_tool_feedback(
        self,
        step_id: int,
        tool_name: str,
        tool_success: bool,
        tool_result: Optional[str] = None
    ) -> None:
        """
        處理工具調用結果反饋
        
        Args:
            step_id: 關聯的步數 ID
            tool_name: 工具名稱
            tool_success: 是否成功
            tool_result: 可選的結果描述
        """
        score = 1.0 if tool_success else 0.1
        
        # 記錄到記憶
        self.memory.record_feedback(
            step_id=step_id,
            score=score,
            comment=f"tool:{tool_name}:{'success' if tool_success else 'failure'}",
            feedback_type=FeedbackType.TOOL_RESULT.value
        )
        
        # 直接更新監控
        interaction = self.memory.get_interaction_by_step(step_id)
        if interaction:
            phase = interaction.phase
            self.monitor.record_action(
                phase=phase,
                action_type="tool_call",
                outcome_score=score,
                step_index=step_id,
                metadata={
                    "tool_name": tool_name,
                    "success": tool_success,
                    "result": tool_result
                }
            )
            
    def _update_monitor_from_feedback(
        self,
        step_id: int,
        new_score: float
    ) -> None:
        """
        根據反饋回溯更新監控歷史
        
        Args:
            step_id: 步數 ID
            new_score: 新的評分
        """
        # 嘗試更新監控中的歷史記錄
        self.monitor.update_historical_score(step_id, new_score)
        
    def _infer_score_from_action(self, action: str) -> float:
        """
        根據用戶行爲推斷評分
        
        Args:
            action: 用戶行爲描述
            
        Returns:
            float: 推斷的評分
        """
        if action in self.POSITIVE_ACTIONS:
            return 0.85
        elif action in self.NEGATIVE_ACTIONS:
            return 0.15
        elif action in self.NEUTRAL_ACTIONS:
            return 0.5
        else:
            # 未知行爲，保守估計
            return 0.4
            
    def _recalculate_efficacy(self) -> None:
        """
        從記憶全量重新計算效能
        
        這是一個代價較高的操作，應定期執行
        """
        # 遍歷所有反饋記錄
        # 重新計算各相位效能
        # 實現略
        pass
        
    def get_feedback_summary(self, window: int = 50) -> Dict[str, Any]:
        """
        獲取反饋摘要
        
        Args:
            window: 窗口大小
            
        Returns:
            Dict: 反饋摘要統計
        """
        recent = self._feedback_buffer[-window:]
        
        if not recent:
            return {
                "count": 0,
                "avg_score": 0.5,
                "positive_ratio": 0.0,
                "negative_ratio": 0.0
            }
            
        scores = [f.score for f in recent]
        positive = sum(1 for s in scores if s >= 0.7)
        negative = sum(1 for s in scores if s <= 0.3)
        
        return {
            "count": len(recent),
            "avg_score": sum(scores) / len(scores),
            "positive_ratio": positive / len(scores),
            "negative_ratio": negative / len(scores),
            "min_score": min(scores),
            "max_score": max(scores)
        }
        
    def clear_buffer(self) -> None:
        """清除反饋緩衝區"""
        self._feedback_buffer.clear()
