"""
行動輸出模組 (Action Output Module)
==================================

負責封裝和管理 Agent 的輸出動作。
本模組處理回應格式化、動作歷史追蹤和工具調用封裝。

This module is responsible for packaging and managing the Agent's output actions.
It handles response formatting, action history tracking, and tool call encapsulation.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field
from enum import Enum
import time
import json


class ActionType(Enum):
    """動作類型枚舉"""
    REPLY = "reply"
    TOOL_CALL = "tool_call"
    REASONING = "reasoning"
    QUESTION = "question"
    REFLECTION = "reflection"
    TRANSITION = "transition"


class ActionStatus(Enum):
    """動作狀態枚舉"""
    PENDING = "pending"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Action:
    """動作數據類"""
    action_type: str
    content: str
    status: str
    timestamp: float
    phase: str
    energy: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    tool_name: Optional[str] = None
    tool_params: Optional[Dict] = None
    tool_result: Optional[str] = None
    duration: float = 0.0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "action_type": self.action_type,
            "content": self.content,
            "status": self.status,
            "timestamp": self.timestamp,
            "phase": self.phase,
            "energy": self.energy,
            "metadata": self.metadata,
            "tool_name": self.tool_name,
            "tool_params": self.tool_params,
            "tool_result": self.tool_result,
            "duration": self.duration,
            "error": self.error
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Action':
        return cls(**data)


class Q1Action:
    """
    Q1 行動輸出管理器
    
    負責創建和管理 Agent 的所有輸出動作，包括：
    - 文本回覆
    - 工具調用
    - 推理過程記錄
    
    Attributes:
        max_history: 最大歷史記錄數
    """
    
    def __init__(self, max_history: int = 100):
        """
        初始化行動管理器
        
        Args:
            max_history: 最大歷史記錄數
        """
        self.max_history = max_history
        self.history: List[Action] = []
        
    def create_reply(
        self,
        content: str,
        phase: str,
        energy: float,
        metadata: Optional[Dict] = None
    ) -> Action:
        """
        創建回覆動作
        
        Args:
            content: 回覆內容
            phase: 當前相位
            energy: 當前能量
            metadata: 額外元數據
            
        Returns:
            Action: 創建的動作對象
        """
        action = Action(
            action_type=ActionType.REPLY.value,
            content=content,
            status=ActionStatus.PENDING.value,
            timestamp=time.time(),
            phase=phase,
            energy=energy,
            metadata=metadata or {}
        )
        
        self._add_to_history(action)
        return action
    
    def create_tool_call(
        self,
        tool_name: str,
        params: Dict,
        phase: str,
        energy: float,
        metadata: Optional[Dict] = None
    ) -> Action:
        """
        創建工具調用動作
        
        Args:
            tool_name: 工具名稱
            params: 工具參數
            phase: 當前相位
            energy: 當前能量
            metadata: 額外元數據
            
        Returns:
            Action: 創建的動作對象
        """
        action = Action(
            action_type=ActionType.TOOL_CALL.value,
            content=f"調用工具: {tool_name}",
            status=ActionStatus.PENDING.value,
            timestamp=time.time(),
            phase=phase,
            energy=energy,
            metadata=metadata or {},
            tool_name=tool_name,
            tool_params=params
        )
        
        self._add_to_history(action)
        return action
    
    def create_reasoning(
        self,
        content: str,
        phase: str,
        energy: float,
        metadata: Optional[Dict] = None
    ) -> Action:
        """
        創建推理動作
        
        Args:
            content: 推理內容
            phase: 當前相位
            energy: 當前能量
            metadata: 額外元數據
            
        Returns:
            Action: 創建的動作對象
        """
        action = Action(
            action_type=ActionType.REASONING.value,
            content=content,
            status=ActionStatus.PENDING.value,
            timestamp=time.time(),
            phase=phase,
            energy=energy,
            metadata=metadata or {}
        )
        
        self._add_to_history(action)
        return action
    
    def mark_executing(self, action: Action) -> None:
        """標記動作為執行中"""
        action.status = ActionStatus.EXECUTING.value
        
    def mark_completed(
        self,
        action: Action,
        result: Optional[str] = None,
        duration: Optional[float] = None
    ) -> None:
        """標記動作為已完成"""
        action.status = ActionStatus.COMPLETED.value
        if result:
            action.tool_result = result
        if duration:
            action.duration = duration
            
    def mark_failed(self, action: Action, error: str) -> None:
        """標記動作為失敗"""
        action.status = ActionStatus.FAILED.value
        action.error = error
        
    def _add_to_history(self, action: Action) -> None:
        """添加到歷史記錄"""
        self.history.append(action)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
            
    def get_recent_actions(self, n: int = 10) -> List[Action]:
        """獲取最近動作"""
        return self.history[-n:]
    
    def get_actions_by_type(self, action_type: str) -> List[Action]:
        """獲取指定類型的動作"""
        return [a for a in self.history if a.action_type == action_type]
    
    def get_actions_by_phase(self, phase: str) -> List[Action]:
        """獲取指定相位的動作"""
        return [a for a in self.history if a.phase == phase]
    
    def get_success_rate(self, action_type: Optional[str] = None) -> float:
        """計算成功率"""
        actions = self.history
        if action_type:
            actions = [a for a in actions if a.action_type == action_type]
            
        if not actions:
            return 0.5
            
        completed = [a for a in actions if a.status == ActionStatus.COMPLETED.value]
        return len(completed) / len(actions)
    
    def export_history(self) -> str:
        """導出歷史記錄為 JSON"""
        return json.dumps([a.to_dict() for a in self.history], ensure_ascii=False, indent=2)
    
    def __repr__(self) -> str:
        return f"Q1Action(history_size={len(self.history)})"
