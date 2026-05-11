"""
自主心跳模組 (Autonomous Heartbeat Module)
==========================================

為 Q1 Agent 提供背景內省能力，打破「應答式」限制。
當沒有外部輸入時，心跳引擎會定期喚醒 Agent 進行自主思考。

Author: MiniMax Agent
Version: 2.0.0
"""

import time
import json
import threading
import logging
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger("q1.heartbeat")


@dataclass
class IntrospectionRecord:
    """內省記錄"""
    timestamp: float
    trigger: str  # "heartbeat" | "idle" | "user_request"
    energy_trend: str
    phase_efficacy_snapshot: Dict[str, float]
    insight: str
    action_taken: Optional[str] = None


class HeartbeatEngine:
    """
    Q1 自主心跳引擎

    功能：
    - 背景線程定期觸發內省
    - 檢測能量/效能趨勢
    - 生成自傳式摘要
    - 在 idle 時主動思考

    類比：這是 Q1 的「潛意識」——即使在沒有對話時，
    也在背景中整理記憶、觀察自身狀態。
    """

    def __init__(
        self,
        agent,
        interval_seconds: float = 300.0,
        enabled: bool = True,
        introspect_on_idle: bool = True,
        max_introspection_turns: int = 3,
    ):
        """
        初始化心跳引擎

        Args:
            agent: Q1Agent 實例
            interval_seconds: 心跳間隔（秒）
            enabled: 是否啟用
            introspect_on_idle: 空閒時是否自動內省
            max_introspection_turns: 每次內省最大輪數
        """
        self.agent = agent
        self.interval = interval_seconds
        self.enabled = enabled
        self.introspect_on_idle = introspect_on_idle
        self.max_turns = max_introspection_turns

        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_beat_time: Optional[float] = None
        self._introspection_count = 0
        self._records: list = []
        self._lock = threading.Lock()

    def start(self) -> None:
        """啟動心跳線程"""
        if not self.enabled:
            logger.info("[Heartbeat] 已禁用，不啟動")
            return
        if self._thread and self._thread.is_alive():
            logger.info("[Heartbeat] 線程已在運行")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info(f"[Heartbeat] 已啟動，間隔 {self.interval}s")

    def stop(self) -> None:
        """停止心跳線程"""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        logger.info("[Heartbeat] 已停止")

    def _loop(self) -> None:
        """心跳主循環"""
        while not self._stop_event.is_set():
            # 等待 interval 秒，或直到 stop 被調用
            triggered = self._stop_event.wait(timeout=self.interval)
            if triggered:
                break

            self._beat()

    def _beat(self) -> None:
        """執行一次心跳"""
        self._last_beat_time = time.time()
        logger.debug("[Heartbeat] 咚...")

        try:
            # 1. 收集狀態快照
            status = self.agent.get_status()
            rhythm = status.get("rhythm", {})
            energy_state = status.get("energy", {})
            efficacy = status.get("phase_efficacy", {})
            mem_stats = status.get("memory_stats", {})

            # 2. 分析能量趨勢
            energy_trend = self._analyze_energy_trend(energy_state)

            # 3. 檢查是否需要內省
            if self.introspect_on_idle:
                insight = self._generate_insight(
                    rhythm, energy_state, efficacy, mem_stats, energy_trend
                )
                self._perform_introspection(insight, energy_trend, efficacy)

            # 4. 寫入自傳式記憶（周期性）
            self._maybe_write_autobiography(rhythm, energy_state, efficacy)

        except Exception as e:
            logger.error(f"[Heartbeat] 心跳異常: {e}")

    def _analyze_energy_trend(self, energy_state: Dict) -> str:
        """分析能量趨勢"""
        recent = self.agent.memory.get_recent_context(limit=10)
        if len(recent) < 3:
            return "insufficient_data"

        energies = [r.energy for r in recent]
        avg_recent = sum(energies[-3:]) / 3
        avg_older = sum(energies[:3]) / 3 if len(energies) >= 6 else avg_recent

        diff = avg_recent - avg_older
        if diff > 0.1:
            return "rising"
        elif diff < -0.1:
            return "falling"
        return "stable"

    def _generate_insight(
        self,
        rhythm: Dict,
        energy_state: Dict,
        efficacy: Dict,
        mem_stats: Dict,
        trend: str,
    ) -> str:
        """生成內省洞察"""
        insights = []
        phase = rhythm.get("phase", "?")
        hexagram = rhythm.get("hexagram", 0)
        energy_val = energy_state.get("value", 0.5)
        total_turns = mem_stats.get("total_interactions", 0)

        insights.append(f"相位: {phase}, 卦象: {hexagram}")
        insights.append(f"能量: {energy_val:.2f} (趨勢: {trend})")
        insights.append(f"總交互輪數: {total_turns}")

        # 檢查低效能相位
        low_phases = [p for p, v in efficacy.items() if v < 0.3]
        if low_phases:
            insights.append(f"注意: 相位 {', '.join(low_phases)} 效能偏低")

        # 檢查長時間無交互
        if self._last_beat_time and total_turns > 0:
            last_interaction = self.agent.memory.get_recent_context(limit=1)
            if last_interaction:
                idle_time = time.time() - last_interaction[0].timestamp
                if idle_time > 600:  # 超過 10 分鐘
                    insights.append(f"已空閒 {idle_time/60:.1f} 分鐘")

        return " | ".join(insights)

    def _perform_introspection(
        self, insight: str, trend: str, efficacy: Dict
    ) -> None:
        """執行內省——將洞察寫入記憶"""
        record = IntrospectionRecord(
            timestamp=time.time(),
            trigger="heartbeat",
            energy_trend=trend,
            phase_efficacy_snapshot=efficacy.copy(),
            insight=insight,
            action_taken="記錄到自傳記憶",
        )
        with self._lock:
            self._records.append(record)
            self._introspection_count += 1

        # 內省記錄獨立存儲，不寫入交互記憶（避免污染對話上下文）
        try:
            intro_path = self.agent.memory.session_path / "introspection.jsonl"
            entry = {
                "id": self._introspection_count,
                "timestamp": time.time(),
                "insight": insight,
                "energy_trend": trend,
                "efficacy": efficacy.copy(),
                "hexagram": self.agent.rhythm.state_dict().get("hexagram", 0),
                "phase": self.agent.rhythm.state_dict().get("phase", "seed"),
            }
            with open(intro_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.warning(f"[Heartbeat] 記錄內省失敗: {e}")

    def _maybe_write_autobiography(
        self, rhythm: Dict, energy_state: Dict, efficacy: Dict
    ) -> None:
        """條件性寫入自傳摘要"""
        # 每 3 次心跳寫一次
        if self._introspection_count % 3 != 0:
            return

        summary = (
            f"心跳內省 #{self._introspection_count} | "
            f"相位 {rhythm.get('phase')} | "
            f"能量 {energy_state.get('value', 0):.2f} | "
            f"效能 {efficacy}"
        )
        logger.info(f"[Heartbeat] 自傳摘要: {summary}")

    def get_status(self) -> Dict[str, Any]:
        """獲取心跳狀態"""
        with self._lock:
            return {
                "enabled": self.enabled,
                "running": self._thread is not None and self._thread.is_alive(),
                "interval_seconds": self.interval,
                "introspection_count": self._introspection_count,
                "last_beat_time": self._last_beat_time,
                "last_beat_human": (
                    datetime.fromtimestamp(self._last_beat_time).isoformat()
                    if self._last_beat_time else None
                ),
                "records_in_memory": len(self._records),
            }

    def force_beat(self) -> str:
        """強制觸發一次心跳（用戶調用）"""
        if not self.enabled:
            return "[Heartbeat] 引擎已禁用"
        self._beat()
        return f"[Heartbeat] 強制觸發完成，累計內省 {self._introspection_count} 次"
