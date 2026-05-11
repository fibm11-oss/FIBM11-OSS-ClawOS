"""
可觀測性模組 (Observability Module)
====================================

提供 Prometheus 指標導出和實時狀態追蹤功能。

This module provides Prometheus metrics export and real-time status tracking.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Dict, Any, Optional
from collections import defaultdict
import time
import json


class Q1Metrics:
    """
    Q1 指標收集器
    
    收集和導出以下指標：
    - 節律步數和相位
    - 上下文能量
    - 各相位效能
    - 回應長度
    - 工具調用
    - 反饋統計
    
    Attributes:
        enabled: 是否啟用指標收集
    """
    
    def __init__(self, enabled: bool = True):
        """
        初始化指標收集器
        
        Args:
            enabled: 是否啟用
        """
        self.enabled = enabled
        
        # 指標存儲
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, list] = defaultdict(list)
        
        # 預定義指標
        self._init_metrics()
        
    def _init_metrics(self) -> None:
        """初始化預定義指標"""
        # 計數器
        self.counters["rhythm_steps_total"] = 0.0
        self.counters["tool_calls_total"] = 0.0
        self.counters["feedback_total"] = 0.0
        self.counters["errors_total"] = 0.0
        
        # 儀表
        self.gauges["current_phase"] = 0.0
        self.gauges["context_energy"] = 0.5
        self.gauges["phase_efficacy_seed"] = 0.5
        self.gauges["phase_efficacy_sprout"] = 0.5
        self.gauges["phase_efficacy_bloom"] = 0.5
        self.gauges["phase_efficacy_fruit"] = 0.5
        
    def increment(self, name: str, value: float = 1.0) -> None:
        """增加計數器"""
        if self.enabled:
            self.counters[name] += value
            
    def set_gauge(self, name: str, value: float) -> None:
        """設置儀表值"""
        if self.enabled:
            self.gauges[name] = value
            
    def observe_histogram(self, name: str, value: float) -> None:
        """記錄直方圖觀測值"""
        if self.enabled:
            self.histograms[name].append(value)
            # 保持最近 1000 個樣本
            if len(self.histograms[name]) > 1000:
                self.histograms[name] = self.histograms[name][-1000:]
                
    def update_from_agent(self, agent: Any) -> None:
        """
        從 Agent 實例更新指標
        
        Args:
            agent: Q1Agent 實例
        """
        if not self.enabled:
            return
            
        # 節律指標
        self.counters["rhythm_steps_total"] += 1
        phase_map = {"seed": 0, "sprout": 1, "bloom": 2, "fruit": 3}
        self.gauges["current_phase"] = phase_map.get(agent.rhythm.phase_name(), -1)
        
        # 能量指標
        self.gauges["context_energy"] = agent.energy.value
        
        # 效能指標
        eff = agent.monitor.get_phase_efficacy()
        for phase, value in eff.items():
            self.gauges[f"phase_efficacy_{phase}"] = value
            
    def record_response(self, length: int) -> None:
        """記錄回應長度"""
        if self.enabled:
            self.observe_histogram("response_length", float(length))
            
    def record_tool_call(self, tool: str, success: bool) -> None:
        """記錄工具調用"""
        if self.enabled:
            self.increment("tool_calls_total")
            self.increment(f"tool_calls_{tool}_total")
            if success:
                self.increment(f"tool_calls_{tool}_success")
            else:
                self.increment(f"tool_calls_{tool}_failure")
                
    def record_feedback(self, feedback_type: str) -> None:
        """記錄反饋"""
        if self.enabled:
            self.increment("feedback_total")
            self.increment(f"feedback_{feedback_type}_total")
            
    def record_error(self) -> None:
        """記錄錯誤"""
        if self.enabled:
            self.increment("errors_total")
            
    def get_all_metrics(self) -> Dict[str, Any]:
        """獲取所有指標"""
        return {
            "counters": dict(self.counters),
            "gauges": dict(self.gauges),
            "histograms": {
                name: self._compute_histogram_stats(values)
                for name, values in self.histograms.items()
            }
        }
        
    def _compute_histogram_stats(self, values: list) -> Dict[str, float]:
        """計算直方圖統計"""
        if not values:
            return {"count": 0, "sum": 0, "mean": 0, "min": 0, "max": 0}
            
        sorted_values = sorted(values)
        n = len(sorted_values)
        
        return {
            "count": n,
            "sum": sum(values),
            "mean": sum(values) / n,
            "min": min(values),
            "max": max(values),
            "p50": sorted_values[n // 2],
            "p95": sorted_values[int(n * 0.95)] if n > 1 else sorted_values[0],
            "p99": sorted_values[int(n * 0.99)] if n > 1 else sorted_values[0]
        }
        
    def export_prometheus(self) -> str:
        """導出 Prometheus 格式指標"""
        lines = []
        
        # 導出計數器
        for name, value in self.counters.items():
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {value}")
            
        # 導出儀表
        for name, value in self.gauges.items():
            lines.append(f"# TYPE {name} gauge")
            lines.append(f"{name} {value}")
            
        # 導出直方圖
        for name, values in self.histograms.items():
            if values:
                stats = self._compute_histogram_stats(values)
                lines.append(f"# TYPE {name} histogram")
                lines.append(f"{name}_count {stats['count']}")
                lines.append(f"{name}_sum {stats['sum']}")
                lines.append(f"{name}_mean {stats['mean']}")
                
        return "\n".join(lines)
        
    def reset(self) -> None:
        """重置所有指標"""
        self.counters.clear()
        self.histograms.clear()
        self._init_metrics()


class StatusTracker:
    """
    實時狀態追蹤器
    
    用於 WebSocket 實時推送或定期狀態查詢
    """
    
    def __init__(self):
        """初始化狀態追蹤器"""
        self.status: Dict[str, Any] = {
            "agent_id": "unknown",
            "uptime": 0,
            "start_time": time.time(),
            "current_state": {}
        }
        
    def update(self, agent: Any) -> None:
        """更新狀態"""
        self.status["uptime"] = time.time() - self.status["start_time"]
        self.status["current_state"] = {
            "hexagram": agent.rhythm.b,
            "phase": agent.rhythm.phase_name(),
            "step": agent.rhythm.step_count,
            "energy": agent.energy.value,
            "energy_level": agent.energy.get_level()
        }
        
    def get_status(self) -> Dict[str, Any]:
        """獲取當前狀態"""
        return self.status.copy()
        
    def to_json(self) -> str:
        """轉換為 JSON"""
        return json.dumps(self.status, ensure_ascii=False)
