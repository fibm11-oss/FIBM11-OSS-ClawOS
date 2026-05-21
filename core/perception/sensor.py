"""
ClawOS System Sensor
=====================

被动传感 —— 持续监控系统状态变化。

感知维度:
    - 文件系统变化（新建/修改/删除文件）
    - 记忆新鲜度（L1/L2/L3 最后写入时间）
    - 资源健康（CPU/内存/磁盘）

Author: Claw
Version: 2.1.0
"""

import os
import time
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger("claw.perception.sensor")


@dataclass
class SensorReading:
    """单次传感器读数"""
    category: str           # fs / memory_freshness / resource
    event: str              # change_detected / stale / healthy
    detail: str             # 人类可读的描述
    value: float            # 量化值 (0.0-1.0 或其他)
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "event": self.event,
            "detail": self.detail,
            "value": self.value,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }


class SystemSensor:
    """
    系统被动传感器。

    持续监控环境变化，产生结构化感知读数。
    被 Decision 层的 PERCEIVE 阶段调用。
    """

    SENSOR_INTERVAL = 60  # 默认传感器间隔（秒）

    def __init__(self, watch_paths: Optional[List[str]] = None):
        """
        Args:
            watch_paths: 需要监控变更的目录路径列表
        """
        self.watch_paths = [Path(p) for p in (watch_paths or ["./memory", "./core"])]
        self._last_readings: List[SensorReading] = []
        self._file_snapshots: Dict[str, Dict[str, float]] = {}  # path → {filename: mtime}
        self._last_scan_time: float = 0.0
        self._take_initial_snapshots()

    def _take_initial_snapshots(self):
        """拍摄初始文件快照"""
        for watch_path in self.watch_paths:
            if not watch_path.exists():
                continue
            snapshot = {}
            for file_path in watch_path.rglob("*"):
                if file_path.is_file():
                    try:
                        snapshot[str(file_path)] = file_path.stat().st_mtime
                    except OSError:
                        continue
            self._file_snapshots[str(watch_path)] = snapshot

    def scan(self, memory_manager: Optional[Any] = None,
             resource_monitor: Optional[Any] = None) -> List[SensorReading]:
        """
        执行一次传感器扫描。

        Args:
            memory_manager: MemoryManager 实例（用于检查记忆新鲜度）
            resource_monitor: ResourceMonitor 实例（用于检查资源状态）

        Returns:
            感知读数列表
        """
        readings: List[SensorReading] = []

        # 1. 文件系统变化检测
        readings.extend(self._scan_filesystem())

        # 2. 记忆新鲜度检查
        if memory_manager:
            readings.extend(self._scan_memory_freshness(memory_manager))

        # 3. 资源健康
        if resource_monitor:
            readings.extend(self._scan_resources(resource_monitor))

        self._last_readings = readings
        self._last_scan_time = time.time()
        return readings

    def _scan_filesystem(self) -> List[SensorReading]:
        """检测文件系统变化"""
        readings = []
        now = time.time()

        for watch_path in self.watch_paths:
            if not watch_path.exists():
                readings.append(SensorReading(
                    category="fs", event="missing",
                    detail=f"监控路径不存在: {watch_path}",
                    value=0.0,
                ))
                continue

            old_snapshot = self._file_snapshots.get(str(watch_path), {})
            new_snapshot = {}
            created = []
            modified = []
            deleted = []

            for file_path in watch_path.rglob("*"):
                if file_path.is_file() and '__pycache__' not in str(file_path):
                    try:
                        fpath = str(file_path)
                        mtime = file_path.stat().st_mtime
                        new_snapshot[fpath] = mtime

                        if fpath not in old_snapshot:
                            created.append(fpath)
                        elif mtime > old_snapshot[fpath]:
                            modified.append(fpath)
                    except OSError:
                        continue

            # 检测删除
            for old_path in old_snapshot:
                if old_path not in new_snapshot:
                    deleted.append(old_path)

            if created:
                readings.append(SensorReading(
                    category="fs", event="files_created",
                    detail=f"{watch_path}: {len(created)} 新文件",
                    value=min(len(created) / 10, 1.0),
                    metadata={"paths": created[:10]},
                ))

            if modified:
                readings.append(SensorReading(
                    category="fs", event="files_modified",
                    detail=f"{watch_path}: {len(modified)} 文件已修改",
                    value=min(len(modified) / 10, 1.0),
                    metadata={"paths": modified[:10]},
                ))

            if deleted:
                readings.append(SensorReading(
                    category="fs", event="files_deleted",
                    detail=f"{watch_path}: {len(deleted)} 文件已删除",
                    value=min(len(deleted) / 5, 0.5),
                    metadata={"paths": deleted[:10]},
                ))

            # 更新快照
            self._file_snapshots[str(watch_path)] = new_snapshot

        # 如果没有检测到任何变化，报告一切正常
        if not readings:
            readings.append(SensorReading(
                category="fs", event="stable",
                detail="文件系统无变化",
                value=1.0,
            ))

        return readings

    def _scan_memory_freshness(self, memory_manager) -> List[SensorReading]:
        """检查记忆新鲜度"""
        readings = []
        mem_status = memory_manager.status()

        # L1 缓存量
        l1_cached = mem_status.get("l1", {}).get("cached_records", 0)
        if l1_cached > 180:
            readings.append(SensorReading(
                category="memory_freshness", event="l1_near_capacity",
                detail=f"L1 缓存接近上限: {l1_cached}/200",
                value=1.0 - (l1_cached / 200),
                metadata={"cached": l1_cached, "max": 200},
            ))

        # L2 文件数
        l2_files = mem_status.get("l2", {}).get("total_files", 0)
        if l2_files > 50:
            readings.append(SensorReading(
                category="memory_freshness", event="l2_growing",
                detail=f"L2 知识文件增长: {l2_files} files",
                value=min(l2_files / 100, 1.0),
                metadata={"total_files": l2_files},
            ))

        # L3 核心记忆大小
        l3_chars = mem_status.get("l3", {}).get("size_chars", 0)
        if l3_chars > 5000:
            readings.append(SensorReading(
                category="memory_freshness", event="l3_bloated",
                detail=f"L3 核心记忆过大: {l3_chars} chars",
                value=min(l3_chars / 10000, 1.0),
                metadata={"size_chars": l3_chars},
            ))

        if not readings:
            readings.append(SensorReading(
                category="memory_freshness", event="healthy",
                detail="记忆系统状态正常",
                value=1.0,
            ))

        return readings

    def _scan_resources(self, resource_monitor) -> List[SensorReading]:
        """检查资源健康"""
        readings = []
        try:
            status = resource_monitor.status()

            cpu = status.get("cpu_percent", 0)
            mem = status.get("memory_percent", 0)

            if cpu > 70:
                readings.append(SensorReading(
                    category="resource", event="cpu_high",
                    detail=f"CPU 使用率偏高: {cpu:.0f}%",
                    value=1.0 - (cpu / 100),
                    metadata={"cpu_percent": cpu},
                ))

            if mem > 80:
                readings.append(SensorReading(
                    category="resource", event="memory_high",
                    detail=f"内存使用率偏高: {mem:.0f}%",
                    value=1.0 - (mem / 100),
                    metadata={"memory_percent": mem},
                ))
        except Exception:
            pass

        if not readings:
            readings.append(SensorReading(
                category="resource", event="healthy",
                detail="资源状态正常",
                value=1.0,
            ))

        return readings

    def get_alert_readings(self, threshold: float = 0.7) -> List[SensorReading]:
        """获取需要关注的感知读数（value 越接近 1.0 越需要关注）"""
        return [r for r in self._last_readings if r.value > threshold]

    def get_summary(self) -> str:
        """生成可读的感知摘要"""
        if not self._last_readings:
            return "📡 感知系统：尚无读数"

        lines = ["📡 感知快照："]
        for reading in self._last_readings[:5]:
            emoji = "⚠️" if reading.value > 0.5 else "✅"
            lines.append(f"  {emoji} [{reading.category}] {reading.detail}")
        return "\n".join(lines)

    def status(self) -> Dict[str, Any]:
        """感知系统状态"""
        return {
            "watch_paths": [str(p) for p in self.watch_paths],
            "last_scan_time": self._last_scan_time,
            "last_scan_iso": (
                datetime.fromtimestamp(self._last_scan_time).isoformat()
                if self._last_scan_time else None
            ),
            "recent_readings": len(self._last_readings),
            "alert_count": len(self.get_alert_readings()),
        }
