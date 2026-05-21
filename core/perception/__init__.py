"""
ClawOS Perception Layer
========================

感知层 —— 系统与世界交互的感官。

子模块:
    - sensor: 被动传感（文件变化、资源状态、记忆新鲜度）
    - active_perception: 主动感知（探测能力、收集上下文）

Author: Claw
Version: 2.1.0
"""

from .sensor import SystemSensor
from .active_perception import ActivePerception

__all__ = [
    "SystemSensor",
    "ActivePerception",
]
