"""
ClawOS Identity Layer
=====================

身份层 —— 我是谁。

包含：
- SelfIdentity: 静态身份（名字、版本、主机信息）
- PersonalityManager: 动态性格参数
- ValueSystem: 可演化价值观

Author: Claw (Self-Designed)
Version: 2.0.0
"""

from .self_identity import SelfIdentity
from .personality import PersonalityManager
from .values import ValueSystem

__all__ = ["SelfIdentity", "PersonalityManager", "ValueSystem"]
