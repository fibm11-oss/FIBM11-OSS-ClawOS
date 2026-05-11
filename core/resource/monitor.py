"""
ClawOS Resource Monitor
========================

系统资源监控 + 显存熔断。

Author: Claw
Version: 2.0.0
"""

import time
import logging
import subprocess
from typing import Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger("claw.resource")


@dataclass
class ResourceSnapshot:
    """资源快照"""
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    gpu_percent: float
    gpu_vram_used_mb: float
    gpu_vram_total_mb: float
    active_threads: int
    timestamp: float


class ResourceMonitor:
    """系统资源监控"""

    def get_snapshot(self) -> ResourceSnapshot:
        """获取当前资源快照"""
        import os
        import threading

        cpu = self._cpu_usage()
        mem_percent, mem_mb = self._memory_usage()
        gpu_percent, vram_used, vram_total = self._gpu_usage()

        return ResourceSnapshot(
            cpu_percent=cpu,
            memory_percent=mem_percent,
            memory_used_mb=mem_mb,
            gpu_percent=gpu_percent,
            gpu_vram_used_mb=vram_used,
            gpu_vram_total_mb=vram_total,
            active_threads=threading.active_count(),
            timestamp=time.time(),
        )

    def is_healthy(self) -> bool:
        """检查系统是否健康"""
        snap = self.get_snapshot()
        return (
            snap.cpu_percent < 80 and
            snap.memory_percent < 85 and
            (snap.gpu_vram_total_mb == 0 or
             snap.gpu_percent < 85)
        )

    def status(self) -> Dict[str, Any]:
        """状态信息"""
        snap = self.get_snapshot()
        return {
            "healthy": self.is_healthy(),
            "cpu": f"{snap.cpu_percent:.1f}%",
            "memory": f"{snap.memory_percent:.1f}% ({snap.memory_used_mb:.0f}MB)",
            "gpu": f"{snap.gpu_percent:.1f}%" if snap.gpu_vram_total_mb > 0 else "N/A",
            "threads": snap.active_threads,
        }

    def _cpu_usage(self) -> float:
        try:
            import psutil
            return psutil.cpu_percent(interval=0.1)
        except ImportError:
            return 0.0

    def _memory_usage(self) -> tuple:
        try:
            import psutil
            mem = psutil.virtual_memory()
            return mem.percent, mem.used / (1024 * 1024)
        except ImportError:
            return 0.0, 0.0

    def _gpu_usage(self) -> tuple:
        """读取 AMD ROCm GPU 使用率"""
        try:
            result = subprocess.run(
                ["rocm-smi", "--showuse", "--json"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                cards = data.get("cards", [])
                if cards:
                    card = cards[0]
                    gpu_use = float(card.get("GPU use", "0%").replace("%", ""))
                    vram = card.get("vram", {})
                    return gpu_use, 0.0, 0.0
        except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
            pass
        return 0.0, 0.0, 0.0


class VRAMCircuitBreaker:
    """显存熔断保护"""

    def __init__(self, threshold: float = 0.85):
        self.threshold = threshold
        self._tripped = False
        self._trip_count = 0

    def check(self) -> bool:
        """检查显存是否安全"""
        try:
            result = subprocess.run(
                ["rocm-smi", "--showvram", "--json"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                cards = data.get("cards", [])
                if cards:
                    vram = cards[0].get("vram", {})
                    total = float(vram.get("total", 0))
                    used = float(vram.get("used", 0))
                    if total > 0:
                        usage = used / total
                        if usage > self.threshold:
                            self._tripped = True
                            self._trip_count += 1
                            logger.critical(
                                f"[VRAM] 熔断！显存使用率 {usage:.1%} "
                                f"({used:.0f}/{total:.0f} MB)"
                            )
                            return False
        except Exception:
            pass
        return True

    def is_tripped(self) -> bool:
        return self._tripped

    def reset(self):
        self._tripped = False

    def status(self) -> Dict[str, Any]:
        return {
            "threshold": self.threshold,
            "tripped": self._tripped,
            "trip_count": self._trip_count,
        }
