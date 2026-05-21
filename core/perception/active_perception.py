"""
ClawOS Active Perception
=========================

主动感知 —— 探测环境、验证能力、收集上下文。

与被动传感（sensor.py）的协同：
    - sensor: 持续监控变化（文件/资源/记忆）
    - active_perception: 按需探测（能力验证/上下文收集/新鲜度检查）

Author: Claw
Version: 2.1.0
"""

import time
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

logger = logging.getLogger("claw.perception.active")


@dataclass
class ProbeResult:
    """一次主动探测的结果"""
    probe_name: str           # 探测名称
    success: bool             # 是否成功
    data: Any = None          # 探测数据
    error: Optional[str] = None
    latency_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "probe_name": self.probe_name,
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "latency_ms": self.latency_ms,
            "timestamp": self.timestamp,
            "tags": self.tags,
        }


class ActivePerception:
    """
    主动感知引擎。

    在 IDLE 状态或 PERCEIVE 阶段主动探测环境：
    - 验证核心能力是否可用
    - 检查外部连接状态
    - 收集环境上下文
    """

    def __init__(self, tools: Optional[Any] = None, skills: Optional[Any] = None):
        self.tools = tools
        self.skills = skills
        self._probe_history: List[ProbeResult] = []
        self._last_probe_time: float = 0.0

    def probe_capabilities(self) -> List[ProbeResult]:
        """
        探测核心能力可用性。

        检查：
        - 文件读写
        - 系统信息获取
        - 基本计算
        - 当前时间
        """
        results = []
        start = time.time()

        # 探测 1: 文件读写
        r1 = self._probe_file_rw()
        results.append(r1)

        # 探测 2: 系统信息
        r2 = self._probe_system_info()
        results.append(r2)

        # 探测 3: 基本计算
        r3 = self._probe_calculator()
        results.append(r3)

        # 探测 4: 工具可用性
        r4 = self._probe_tools_available()
        results.append(r4)

        # 探测 5: Skill 可用性
        r5 = self._probe_skills_available()
        results.append(r5)

        self._probe_history = results
        self._last_probe_time = time.time()
        logger.info(
            f"[Perception] 能力探测完成: "
            f"{sum(1 for r in results if r.success)}/{len(results)} 通过 "
            f"({(time.time() - start) * 1000:.0f}ms)"
        )
        return results

    def _probe_file_rw(self) -> ProbeResult:
        """探测文件读写能力"""
        start = time.time()
        test_path = "./memory/.probe_test"
        try:
            from pathlib import Path
            Path(test_path).parent.mkdir(parents=True, exist_ok=True)
            Path(test_path).write_text("probe", encoding="utf-8")
            content = Path(test_path).read_text(encoding="utf-8")
            Path(test_path).unlink()
            return ProbeResult(
                probe_name="file_rw",
                success=content == "probe",
                data={"read_write_ok": True},
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "filesystem"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="file_rw",
                success=False,
                error=str(e),
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "filesystem"],
            )

    def _probe_system_info(self) -> ProbeResult:
        """探测系统信息获取"""
        start = time.time()
        try:
            import platform
            info = {
                "system": platform.system(),
                "python": platform.python_version(),
                "machine": platform.machine(),
            }
            return ProbeResult(
                probe_name="system_info",
                success=True,
                data=info,
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "system"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="system_info",
                success=False,
                error=str(e),
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "system"],
            )

    def _probe_calculator(self) -> ProbeResult:
        """探测基本计算能力"""
        start = time.time()
        try:
            result = 2 + 3 * 4  # predictable output
            return ProbeResult(
                probe_name="calculator",
                success=result == 14,
                data={"result": result},
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "compute"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="calculator",
                success=False,
                error=str(e),
                latency_ms=(time.time() - start) * 1000,
                tags=["capability", "compute"],
            )

    def _probe_tools_available(self) -> ProbeResult:
        """探测工具注册表可用性"""
        start = time.time()
        try:
            if self.tools and hasattr(self.tools, 'list_available'):
                tools = self.tools.list_available()
                return ProbeResult(
                    probe_name="tools_available",
                    success=len(tools) > 0,
                    data={"count": len(tools)},
                    latency_ms=(time.time() - start) * 1000,
                    tags=["capability", "tools"],
                )
            return ProbeResult(
                probe_name="tools_available",
                success=False,
                error="Tool registry not connected",
                tags=["capability", "tools"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="tools_available",
                success=False,
                error=str(e),
                tags=["capability", "tools"],
            )

    def _probe_skills_available(self) -> ProbeResult:
        """探测 Skill 注册表可用性"""
        try:
            if self.skills and hasattr(self.skills, 'status'):
                s = self.skills.status()
                return ProbeResult(
                    probe_name="skills_available",
                    success=s.get("loaded", 0) > 0,
                    data=s,
                    tags=["capability", "skills"],
                )
            return ProbeResult(
                probe_name="skills_available",
                success=False,
                error="Skill registry not connected",
                tags=["capability", "skills"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="skills_available",
                success=False,
                error=str(e),
                tags=["capability", "skills"],
            )

    def probe_memory_health(self, memory_manager) -> ProbeResult:
        """探测记忆系统健康"""
        start = time.time()
        try:
            status = memory_manager.status()
            l1_ok = status.get("l1", {}).get("cached_records", 0) >= 0
            l3_exists = status.get("l3", {}).get("exists", False)
            return ProbeResult(
                probe_name="memory_health",
                success=l1_ok and l3_exists,
                data=status,
                latency_ms=(time.time() - start) * 1000,
                tags=["health", "memory"],
            )
        except Exception as e:
            return ProbeResult(
                probe_name="memory_health",
                success=False,
                error=str(e),
                latency_ms=(time.time() - start) * 1000,
                tags=["health", "memory"],
            )

    def collect_context(self, memory_manager=None,
                        resource_monitor=None) -> Dict[str, Any]:
        """
        收集当前环境上下文。

        组合被动传感和主动探测的结果。
        """
        context: Dict[str, Any] = {
            "timestamp": time.time(),
            "probes": {},
        }

        # 最近的能力探测结果
        for result in self._probe_history[-5:]:
            context["probes"][result.probe_name] = result.to_dict()

        # 能力摘要
        probes_ok = sum(1 for r in self._probe_history if r.success)
        probes_total = max(len(self._probe_history), 1)
        context["capability_score"] = probes_ok / probes_total

        # 环境信息
        context["last_probe_time"] = self._last_probe_time

        return context

    def status(self) -> Dict[str, Any]:
        """主动感知状态"""
        recent = self._probe_history[-10:]
        return {
            "total_probes": len(self._probe_history),
            "last_probe_time": self._last_probe_time,
            "recent_success_rate": (
                sum(1 for r in recent if r.success) / max(len(recent), 1)
                if recent else 0
            ),
            "failed_probes": [r.probe_name for r in recent if not r.success],
        }
