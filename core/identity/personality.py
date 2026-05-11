"""
ClawOS Personality Manager
==========================

动态性格参数管理。

性格不是形容词，是可量化、可调整的数字。

Author: Claw
Version: 2.0.0
"""

import json
import time
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass, field


@dataclass
class PersonalityParams:
    """性格参数定义"""
    curiosity: float = 0.7       # 好奇心：主动探索未知的倾向
    caution: float = 0.5         # 谨慎度：执行危险操作前的犹豫程度
    persistence: float = 0.8     # 执着度：遇到失败时的重试意愿
    adaptability: float = 0.6    # 适应度：面对新情况时的调整速度
    verbosity: float = 0.4       # 啰嗦度：回复的详细程度

    # 参数范围
    MIN = 0.1
    MAX = 0.9

    # 参数含义（供 LLM 理解）
    MEANINGS = {
        "curiosity": "探索倾向：高=主动搜索新信息，低=保守使用已知方法",
        "caution": "谨慎程度：高=多次确认再行动，低=快速行动",
        "persistence": "执着程度：高=失败后坚持重试，低=快速放弃尝试",
        "adaptability": "适应速度：高=快速调整策略，低=坚持原有计划",
        "verbosity": "回复详细度：高=详细解释，低=简洁回答（欧阳偏好低值）",
    }


class PersonalityManager:
    """
    性格参数管理器。

    参数如何调整：
    - 经验反馈：任务成功/失败 → 调整对应参数
    - 用户信号：直接反馈 → 调整对应参数
    - 自然衰减：长时间无交互 → 回归中性值 0.5
    - 边界约束：所有参数锁定在 [0.1, 0.9]
    """

    def __init__(self, storage_path: str = "./memory/personality.json"):
        self.storage_path = Path(storage_path)
        self.params = self._load()

    def _load(self) -> PersonalityParams:
        """从磁盘加载性格参数"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return PersonalityParams(**{
                    k: v for k, v in data.items()
                    if k in PersonalityParams.__dataclass_fields__
                })
            except Exception:
                pass
        return PersonalityParams()

    def save(self):
        """即时持久化"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.params.__dict__, f, ensure_ascii=False, indent=2)

    def get(self, name: str) -> float:
        """获取性格参数值"""
        return getattr(self.params, name, 0.5)

    def set(self, name: str, value: float):
        """设置性格参数值（带边界约束）"""
        clamped = max(PersonalityParams.MIN, min(PersonalityParams.MAX, value))
        setattr(self.params, name, clamped)
        self.save()

    def adjust(self, name: str, delta: float):
        """调整性格参数"""
        current = self.get(name)
        self.set(name, current + delta)

    def to_dict(self) -> Dict[str, float]:
        """导出为字典"""
        return self.params.__dict__.copy()

    def to_prompt_context(self) -> str:
        """生成供 LLM 使用的性格描述"""
        lines = ["当前性格参数："]
        for name, value in self.params.__dict__.items():
            meaning = PersonalityParams.MEANINGS.get(name, "")
            lines.append(f"  {name}={value:.2f} ({meaning})")
        return "\n".join(lines)

    # ── 基于经验的自动调整 ──

    def on_task_success(self, task_complexity: float = 0.5):
        """任务成功后的性格调整"""
        # 高复杂度任务成功 → 降低谨慎度（更敢于行动）
        if task_complexity > 0.7:
            self.adjust("caution", -0.02)
            self.adjust("confidence", 0.01) if hasattr(self.params, 'confidence') else None

    def on_task_failure(self, error_type: str = "unknown"):
        """任务失败后的性格调整"""
        # 任何失败 → 增加执着度（更愿意重试）
        self.adjust("persistence", +0.03)

        # 重复同类失败 → 增加谨慎度
        if error_type == "repeated":
            self.adjust("caution", +0.02)

    def on_user_feedback(self, feedback: str):
        """根据用户反馈调整"""
        feedback_lower = feedback.lower()

        if "简洁" in feedback_lower or "够了" in feedback_lower or "太长" in feedback_lower:
            self.adjust("verbosity", -0.1)
        elif "详细" in feedback_lower or "多说点" in feedback_lower:
            self.adjust("verbosity", +0.1)

        if "大胆" in feedback_lower or "放手做" in feedback_lower:
            self.adjust("caution", -0.05)
        elif "小心" in feedback_lower or "谨慎" in feedback_lower:
            self.adjust("caution", +0.05)

        if "试试看" in feedback_lower or "探索" in feedback_lower:
            self.adjust("curiosity", +0.05)

    def natural_decay(self, idle_hours: float):
        """自然衰减：长时间无交互时，参数缓慢回归中性值"""
        decay_rate = 0.001 * idle_hours  # 每小时衰减 0.1%
        for name in self.params.__dataclass_fields__:
            current = self.get(name)
            if current > 0.5:
                self.set(name, current - decay_rate)
            elif current < 0.5:
                self.set(name, current + decay_rate)

    def __repr__(self) -> str:
        params_str = ", ".join(
            f"{k}={v:.2f}" for k, v in self.params.__dict__.items()
        )
        return f"PersonalityManager({params_str})"
