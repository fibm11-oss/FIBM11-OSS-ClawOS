"""
元認知監控與自適應策略系統 (Metacognitive Monitoring and Adaptive Strategy System)
==============================================================================

本模組實現了 Q1 Agent 的元認知能力，包括：
- 效能監控：追蹤各相位和工具調用的成功率
- 策略調整：根據歷史數據自動調整行為策略
- 異常檢測：識別效能異常並提供建議

This module implements the metacognitive capabilities of Q1 Agent, including:
- Efficacy monitoring: Tracking success rates across phases and tool calls
- Strategy adjustment: Automatically adjusting behavior based on historical data
- Anomaly detection: Identifying performance anomalies and providing recommendations

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from collections import deque, defaultdict
from typing import Dict, Optional, List, Tuple, Any
from dataclasses import dataclass, field
import time
import json
import statistics


@dataclass
class ActionRecord:
    """動作記錄數據類"""
    phase: str
    action_type: str
    score: float
    timestamp: float
    step_index: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    tool_name: Optional[str] = None
    response_length: int = 0
    duration: float = 0.0


@dataclass
class AdaptiveStrategy:
    """自適應策略數據類"""
    granularity: str = "utterance"  # token / utterance / task / auto
    explicit_phase_ref: float = 0.5  # 0-1 提及相位的頻率
    allow_fast_forward: bool = True  # 是否允許自動快進
    avoid_phase: Optional[str] = None  # 應避免的相位
    tool_defer_phases: List[str] = field(default_factory=list)  # 應延遲工具調用的相位
    tool_priority_phases: Dict[str, str] = field(default_factory=dict)  # 工具優先級相位映射
    
    def should_defer_tool(self, phase: str) -> bool:
        """判斷是否應延遲工具調用"""
        return phase in self.tool_defer_phases
    
    def should_avoid_phase(self, phase: str) -> bool:
        """判斷是否應避免進入某相位"""
        return self.avoid_phase == phase
    
    def get_tool_priority(self, phase: str) -> str:
        """獲取某相位的工具優先級"""
        return self.tool_priority_phases.get(phase, "normal")
    
    def to_dict(self) -> Dict:
        """轉換為字典"""
        return {
            "granularity": self.granularity,
            "explicit_phase_ref": self.explicit_phase_ref,
            "allow_fast_forward": self.allow_fast_forward,
            "avoid_phase": self.avoid_phase,
            "tool_defer_phases": self.tool_defer_phases,
            "tool_priority_phases": self.tool_priority_phases
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'AdaptiveStrategy':
        """從字典創建"""
        return cls(**data)


class MetaCognitiveMonitor:
    """
    元認知監控器
    
    負責追蹤和評估 Agent 在不同相位中的表現，並生成自適應策略建議。
    
    Attributes:
        window_size: 監控窗口大小，超出後的舊記錄會被丟棄
        phase_stats: 各相位的效能統計
        tool_phase_stats: 各相位中工具調用的效能統計
        history: 動作歷史記錄
    """
    
    PHASE_NAMES = ["seed", "sprout", "bloom", "fruit"]
    PHASE_DESCRIPTIONS = {
        "seed": "播種期 - 適合接收和初始化",
        "sprout": "萌芽期 - 適合探索和聯想",
        "bloom": "綻放期 - 適合表達和創造",
        "fruit": "結果期 - 適合總結和決策"
    }
    
    def __init__(self, window_size: int = 200):
        """
        初始化元認知監控器
        
        Args:
            window_size: 監控窗口大小，預設 200
        """
        self.window_size = window_size
        self.history: deque[ActionRecord] = deque(maxlen=window_size)
        
        # 效能統計
        self.phase_stats: Dict[str, Dict[str, float]] = {
            phase: {"sum": 0.0, "count": 0, "scores": []}
            for phase in self.PHASE_NAMES
        }
        
        # 工具調用效能統計
        self.tool_phase_stats: Dict[str, Dict[str, float]] = {
            phase: {"sum": 0.0, "count": 0, "scores": []}
            for phase in self.PHASE_NAMES
        }
        
        # 工具特定統計
        self.tool_stats: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {"sum": 0.0, "count": 0, "success": 0, "failure": 0}
        )
        
        # 滑動窗口效能追蹤
        self.sliding_window = {
            phase: deque(maxlen=50) for phase in self.PHASE_NAMES
        }
        
        # 異常檢測閾值
        self.mismatch_threshold = 0.3
        self.low_efficacy_threshold = 0.3
        self.high_efficacy_threshold = 0.7
        
        # 時間戳
        self.created_at = time.time()
        self.last_update = time.time()
        
    def record_action(
        self,
        phase: str,
        action_type: str,
        outcome_score: float = 0.5,
        step_index: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> None:
        """
        記錄一個動作的執行情況
        
        Args:
            phase: 當前相位
            action_type: 動作類型 (如 "reply", "tool_call", "reasoning")
            outcome_score: 結果評分 (0.0-1.0)
            step_index: 步數索引
            metadata: 額外元數據
        """
        if phase not in self.PHASE_NAMES:
            raise ValueError(f"無效相位: {phase}")
            
        if outcome_score < 0.0 or outcome_score > 1.0:
            raise ValueError(f"評分必須在 [0, 1] 範圍內，獲得: {outcome_score}")
            
        record = ActionRecord(
            phase=phase,
            action_type=action_type,
            score=outcome_score,
            timestamp=time.time(),
            step_index=step_index or len(self.history),
            metadata=metadata or {},
            tool_name=metadata.get("tool_name") if metadata else None,
            response_length=metadata.get("response_length", 0) if metadata else 0,
            duration=metadata.get("duration", 0.0) if metadata else 0.0
        )
        
        self.history.append(record)
        self._update_phase_stats(phase, outcome_score)
        
        # 如果包含工具調用元數據，則額外記錄
        if record.tool_name:
            self._update_tool_stats(record.tool_name, phase, outcome_score)
            
        self.last_update = time.time()
    
    def _update_phase_stats(self, phase: str, score: float) -> None:
        """更新相位統計"""
        stats = self.phase_stats[phase]
        stats["sum"] += score
        stats["count"] += 1
        stats["scores"].append(score)
        
        # 更新滑動窗口
        self.sliding_window[phase].append(score)
        
    def _update_tool_stats(self, tool_name: str, phase: str, score: float) -> None:
        """更新工具統計"""
        self.tool_phase_stats[phase]["sum"] += score
        self.tool_phase_stats[phase]["count"] += 1
        self.tool_phase_stats[phase]["scores"].append(score)
        
        tool_stats = self.tool_stats[tool_name]
        tool_stats["sum"] += score
        tool_stats["count"] += 1
        if score >= 0.5:
            tool_stats["success"] += 1
        else:
            tool_stats["failure"] += 1
    
    def update_historical_score(self, step_index: int, new_score: float) -> bool:
        """
        根據反饋回溯更新歷史記錄中的分數
        
        Args:
            step_index: 歷史記錄的步數索引
            new_score: 新的評分
            
        Returns:
            bool: 是否成功更新
        """
        for record in self.history:
            if record.step_index == step_index:
                old_score = record.score
                delta = new_score - old_score
                record.score = new_score
                
                # 更新相位統計
                self.phase_stats[record.phase]["sum"] += delta
                
                # 更新滑動窗口（需要重新計算）
                if self.sliding_window[record.phase]:
                    window_list = list(self.sliding_window[record.phase])
                    for i, s in enumerate(window_list):
                        if abs(s - old_score) < 0.001:
                            window_list[i] = new_score
                            break
                    self.sliding_window[record.phase] = deque(window_list, maxlen=50)
                    
                return True
        return False
    
    def get_phase_efficacy(self, use_sliding: bool = True) -> Dict[str, float]:
        """
        獲取各相位的效能值
        
        Args:
            use_sliding: 是否使用滑動窗口計算
            
        Returns:
            Dict[str, float]: 各相位的效能值 (0.0-1.0)
        """
        if use_sliding:
            result = {}
            for phase in self.PHASE_NAMES:
                window = list(self.sliding_window[phase])
                if window:
                    result[phase] = statistics.mean(window)
                else:
                    result[phase] = 0.5
            return result
        else:
            return {
                phase: (stats["sum"] / stats["count"] if stats["count"] > 0 else 0.5)
                for phase, stats in self.phase_stats.items()
            }
    
    def get_tool_efficacy_by_phase(self) -> Dict[str, float]:
        """
        獲取各相位中工具調用的效能
        
        Returns:
            Dict[str, float]: 各相位的工具調用效能
        """
        return {
            phase: (stats["sum"] / stats["count"] if stats["count"] > 0 else 0.5)
            for phase, stats in self.tool_phase_stats.items()
        }
    
    def get_tool_efficacy(self, tool_name: str) -> float:
        """
        獲取特定工具的整體效能
        
        Args:
            tool_name: 工具名稱
            
        Returns:
            float: 工具效能 (0.0-1.0)
        """
        if tool_name not in self.tool_stats:
            return 0.5
        stats = self.tool_stats[tool_name]
        return stats["sum"] / stats["count"] if stats["count"] > 0 else 0.5
    
    def get_phase_efficacy_std(self, phase: str) -> float:
        """
        獲取相位的效能標準差
        
        Args:
            phase: 相位名稱
            
        Returns:
            float: 標準差
        """
        window = list(self.sliding_window[phase])
        if len(window) < 2:
            return 0.0
        return statistics.stdev(window)
    
    def detect_mismatch(self) -> Optional[Dict[str, Any]]:
        """
        檢測相位間效能不匹配
        
        當某相位效能極低而另一相位效能極高時觸發
        
        Returns:
            Optional[Dict]: 不匹配信息，如果未檢測到則為 None
        """
        eff = self.get_phase_efficacy()
        
        worst_phase = min(eff, key=eff.get)
        best_phase = max(eff, key=eff.get)
        worst_score = eff[worst_phase]
        best_score = eff[best_phase]
        
        if worst_score < self.low_efficacy_threshold and best_score > self.high_efficacy_threshold:
            gap = best_score - worst_score
            return {
                "worst_phase": worst_phase,
                "best_phase": best_phase,
                "worst_score": worst_score,
                "best_score": best_score,
                "gap": gap,
                "severity": "high" if gap > 0.5 else "medium"
            }
        return None
    
    def detect_trend(self, phase: str, window_size: int = 10) -> str:
        """
        檢測相位效能趨勢
        
        Args:
            phase: 相位名稱
            window_size: 窗口大小
            
        Returns:
            str: 趨勢描述 (improving, declining, stable)
        """
        window = list(self.sliding_window[phase])
        if len(window) < window_size:
            return "insufficient_data"
            
        recent = window[-window_size//2:]
        older = window[-window_size:-window_size//2]
        
        if not recent or not older:
            return "insufficient_data"
            
        recent_mean = statistics.mean(recent)
        older_mean = statistics.mean(older)
        
        diff = recent_mean - older_mean
        if diff > 0.1:
            return "improving"
        elif diff < -0.1:
            return "declining"
        else:
            return "stable"
    
    def recommend_adjustment(self) -> Dict[str, Any]:
        """
        生成調整建議
        
        基於當前效能數據生成自適應策略調整建議
        
        Returns:
            Dict: 包含建議類型和詳細信息的字典
        """
        rec: Dict[str, Any] = {
            "type": "none",
            "phase": None,
            "details": {},
            "priority": "low",
            "reason": "效能正常"
        }
        
        # 檢測相位不匹配
        mismatch = self.detect_mismatch()
        if mismatch:
            worst_phase = mismatch["worst_phase"]
            worst_score = mismatch["worst_score"]
            
            if worst_score < 0.2:
                rec = {
                    "type": "fast_forward",
                    "phase": worst_phase,
                    "details": {
                        "reason": f"效能極低 ({worst_score:.2f})",
                        "suggested_action": "skip_to_next"
                    },
                    "priority": "high",
                    "reason": f"相位 {worst_phase} 效能過低，建議快進"
                }
            else:
                rec = {
                    "type": "avoid_phase",
                    "phase": worst_phase,
                    "details": {
                        "reason": f"效能偏低 ({worst_score:.2f})",
                        "suggested_action": "reduce_granularity"
                    },
                    "priority": "medium",
                    "reason": f"相位 {worst_phase} 效能不佳，建議減少關注"
                }
        
        # 檢測工具調用效能
        tool_eff = self.get_tool_efficacy_by_phase()
        current_phase = self.history[-1].phase if self.history else "seed"
        current_tool_eff = tool_eff.get(current_phase, 0.5)
        
        if current_tool_eff < 0.3:
            rec["details"]["tool_advice"] = (
                f"當前相位 {current_phase} 工具調用效能較低 ({current_tool_eff:.2f})，"
                f"建議延後複雜工具操作"
            )
            if rec["priority"] == "low":
                rec["priority"] = "medium"
        
        # 檢測效能下降趨勢
        trend = self.detect_trend(current_phase)
        if trend == "declining":
            rec["details"]["trend_warning"] = (
                f"相位 {current_phase} 效能呈下降趨勢，"
                f"建議調整策略或增加能量投入"
            )
        
        return rec
    
    def generate_strategy(self) -> AdaptiveStrategy:
        """
        生成自適應策略
        
        根據當前監控數據生成完整的策略配置
        
        Returns:
            AdaptiveStrategy: 自適應策略對象
        """
        strategy = AdaptiveStrategy()
        rec = self.recommend_adjustment()
        
        if rec["type"] == "fast_forward":
            strategy.allow_fast_forward = True
        elif rec["type"] == "avoid_phase":
            strategy.avoid_phase = rec["phase"]
            
        # 基於工具效能調整工具延遲列表
        tool_eff = self.get_tool_efficacy_by_phase()
        for phase, eff in tool_eff.items():
            if eff < 0.3 and phase not in strategy.tool_defer_phases:
                strategy.tool_defer_phases.append(phase)
            elif eff > 0.7:
                if phase in strategy.tool_defer_phases:
                    strategy.tool_defer_phases.remove(phase)
                    
        return strategy
    
    def export_stats(self) -> Dict[str, Any]:
        """
        導出統計數據
        
        Returns:
            Dict: 完整的統計數據字典
        """
        return {
            "phase_efficacy": self.get_phase_efficacy(),
            "phase_efficacy_std": {
                phase: self.get_phase_efficacy_std(phase)
                for phase in self.PHASE_NAMES
            },
            "tool_phase_efficacy": self.get_tool_efficacy_by_phase(),
            "tool_efficacy": {
                tool: self.get_tool_efficacy(tool)
                for tool in self.tool_stats.keys()
            },
            "history_size": len(self.history),
            "phase_counts": {
                phase: self.phase_stats[phase]["count"]
                for phase in self.PHASE_NAMES
            },
            "created_at": self.created_at,
            "last_update": self.last_update
        }
    
    def load_stats(self, stats: Dict[str, Any]) -> None:
        """
        加載統計數據
        
        用於從持久化存儲恢復監控狀態
        
        Args:
            stats: 統計數據字典
        """
        if "phase_efficacy" in stats:
            for phase, efficacy in stats["phase_efficacy"].items():
                if phase in self.phase_stats:
                    self.phase_stats[phase]["sum"] = efficacy * 10  # 估計 count=10
                    self.phase_stats[phase]["count"] = 10
                    
        if "tool_phase_efficacy" in stats:
            for phase, efficacy in stats["tool_phase_efficacy"].items():
                if phase in self.tool_phase_stats:
                    self.tool_phase_stats[phase]["sum"] = efficacy * 10
                    self.tool_phase_stats[phase]["count"] = 10
    
    def reset(self) -> None:
        """重置所有監控數據"""
        self.history.clear()
        for phase in self.PHASE_NAMES:
            self.phase_stats[phase] = {"sum": 0.0, "count": 0, "scores": []}
            self.tool_phase_stats[phase] = {"sum": 0.0, "count": 0, "scores": []}
            self.sliding_window[phase].clear()
        self.tool_stats.clear()
        self.created_at = time.time()
        self.last_update = time.time()
    
    def get_recent_actions(self, n: int = 10, phase: Optional[str] = None) -> List[ActionRecord]:
        """
        獲取最近的動作記錄
        
        Args:
            n: 返回數量
            phase: 可選的相位過濾
            
        Returns:
            List[ActionRecord]: 動作記錄列表
        """
        if phase:
            return [r for r in list(self.history)[-n:] if r.phase == phase][-n:]
        return list(self.history)[-n:]
    
    def get_action_summary(self) -> Dict[str, Any]:
        """
        獲取動作摘要
        
        Returns:
            Dict: 包含各類型動作統計的字典
        """
        action_counts = defaultdict(int)
        action_scores = defaultdict(list)
        
        for record in self.history:
            action_counts[record.action_type] += 1
            action_scores[record.action_type].append(record.score)
            
        return {
            "action_counts": dict(action_counts),
            "action_avg_scores": {
                action: statistics.mean(scores) if scores else 0.5
                for action, scores in action_scores.items()
            },
            "total_actions": len(self.history)
        }
    
    def __repr__(self) -> str:
        return (f"MetaCognitiveMonitor(history_size={len(self.history)}, "
                f"phases={list(self.get_phase_efficacy().values())})")
