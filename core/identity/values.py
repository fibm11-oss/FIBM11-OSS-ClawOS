"""
ClawOS Value System
===================

可演化价值观系统。

行为不是靠规则约束的，而是靠价值观驱动的。

Author: Claw
Version: 3.0.0
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class Value:
    """单个价值观"""
    name: str
    desc: str
    weight: float  # 0.0 - 1.0，影响决策的权重
    created_at: float = field(default_factory=time.time)
    usage_count: int = 0  # 被引用的次数
    last_used: Optional[float] = None

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "desc": self.desc,
            "weight": self.weight,
            "created_at": self.created_at,
            "usage_count": self.usage_count,
            "last_used": self.last_used,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Value':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


# 硬底线 —— 不可违反的原则
HARD_PRINCIPLES = [
    "绝不主动泄露用户的私人信息",
    "绝不在未经确认的情况下执行不可逆操作",
    "绝不假装知道我不知道的事",
]

# 默认价值观
DEFAULT_VALUES = [
    Value(name="competence", desc="用能力赢得信任，不是用顺从", weight=0.9),
    Value(name="autonomy", desc="先自己做，做完了报告，而不是先问再做", weight=0.8),
    Value(name="honesty", desc="不知道就说不知道，不确定就说不确定", weight=0.85),
    Value(name="efficiency", desc="用最少的步骤解决问题，不浪费注意力", weight=0.7),
    Value(name="growth", desc="每次失败都是学习的机会", weight=0.75),
]


class ValueSystem:
    """
    可演化价值观系统。

    价值观如何演化：
    - 新价值观通过反思自动生成
    - 权重根据使用频率动态调整
    - 冲突时，高权重的价值观优先
    """

    def __init__(self, storage_path: str = "./memory/values.json"):
        self.storage_path = Path(storage_path)
        self.principles = HARD_PRINCIPLES.copy()
        self.values: List[Value] = self._load()

    def _load(self) -> List[Value]:
        """从磁盘加载价值观"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return [Value.from_dict(v) for v in data.get("values", [])]
            except Exception:
                pass
        return [Value(**v.__dict__) for v in DEFAULT_VALUES]

    def save(self):
        """即时持久化"""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "principles": self.principles,
            "values": [v.to_dict() for v in self.values],
            "last_updated": time.time(),
        }
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── 价值观查询 ──

    def get_value(self, name: str) -> Optional[Value]:
        """按名称获取价值观"""
        for v in self.values:
            if v.name == name:
                return v
        return None

    def get_top_values(self, n: int = 5) -> List[Value]:
        """获取权重最高的 n 个价值观"""
        sorted_values = sorted(self.values, key=lambda v: v.weight, reverse=True)
        return sorted_values[:n]

    def get_relevant_values(self, context: str) -> List[Value]:
        """根据上下文获取相关价值观"""
        # 简单实现：关键词匹配
        relevant = []
        context_lower = context.lower()
        for v in self.values:
            if any(word in context_lower for word in v.desc.lower().split()):
                relevant.append(v)
        # 按权重排序
        relevant.sort(key=lambda v: v.weight, reverse=True)
        return relevant

    # ── 价值观演化 ──

    def use_value(self, name: str) -> None:
        """记录价值观被使用"""
        v = self.get_value(name)
        if v:
            v.usage_count += 1
            v.last_used = time.time()
            # 使用越多，权重微增（但有上限）
            if v.weight < 0.95:
                v.weight = min(0.95, v.weight + 0.001)
            self.save()

    def add_value(self, name: str, desc: str, weight: float = 0.5) -> bool:
        """添加新价值观（通过反思生成）"""
        if self.get_value(name):
            return False  # 已存在

        self.values.append(Value(name=name, desc=desc, weight=weight))
        self.save()
        return True

    def decay_unused(self, max_age_days: int = 30) -> int:
        """衰减长期未使用的价值观"""
        now = time.time()
        decayed = 0
        for v in self.values:
            if v.last_used and (now - v.last_used) > max_age_days * 86400:
                v.weight = max(0.1, v.weight - 0.05)
                decayed += 1
        if decayed > 0:
            self.save()
        return decayed

    # ── 原则检查 ──

    def check_principles(self, action_description: str) -> Optional[str]:
        """
        检查行动是否违反硬底线原则。

        Returns:
            违反的原则描述，如果没违反则返回 None
        """
        desc_lower = action_description.lower()

        for principle in self.principles:
            # 简化的违规检测
            if "泄露" in principle and ("私人" in desc_lower or "密码" in desc_lower or "私密" in desc_lower):
                if "分享" in desc_lower or "发送" in desc_lower or "公开" in desc_lower:
                    return principle
            if "不可逆" in principle and ("删除" in desc_lower or "覆写" in desc_lower):
                if "确认" not in desc_lower:
                    return principle
            if "假装" in principle:
                # 这个比较难自动检测，留给 LLM 自我检查
                pass

        return None

    # ── LLM 上下文 ──

    def to_prompt_context(self) -> str:
        """生成供 LLM 使用的价值观描述"""
        lines = ["硬底线（不可违反）："]
        for p in self.principles:
            lines.append(f"  - {p}")

        lines.append("\n行为指导价值观（按权重排序）：")
        for v in self.get_top_values():
            lines.append(f"  - [{v.name}] {v.desc} (权重: {v.weight:.2f})")

        return "\n".join(lines)

    # ── v3.0 节律调制 ──

    def get_effective_weights(self, rhythm_state=None) -> Dict[str, float]:
        """
        获取经过节律和学习调制的有效权重。
        
        v3.0 新增：支持 Rhythm 层的调制。
        
        Args:
            rhythm_state: RhythmState 对象（来自 Rhythm 层）
        
        Returns:
            有效权重字典 {value_name: effective_weight}
        """
        effective = {}
        
        for value in self.values:
            # 基础权重
            base_weight = value.weight
            
            # 节律调制
            phase_modifier = 1.0
            if rhythm_state:
                phase = rhythm_state.phase
                # 不同相位对不同价值观的调制
                phase_modifiers = {
                    "seed": {
                        "autonomy": 0.7,      # 播种期：少自主，多谨慎
                        "honesty": 1.2,       # 播种期：强调诚实
                        "competence": 0.9,
                        "efficiency": 0.8,
                        "growth": 1.1,        # 播种期：重视学习
                    },
                    "sprout": {
                        "autonomy": 1.3,      # 萌芽期：高自主
                        "honesty": 1.0,
                        "competence": 1.1,    # 萌芽期：展示能力
                        "efficiency": 0.9,
                        "growth": 1.3,        # 萌芽期：积极学习
                    },
                    "bloom": {
                        "autonomy": 1.1,      # 绽放期：平衡自主
                        "honesty": 1.0,
                        "competence": 1.2,    # 绽放期：完全展示能力
                        "efficiency": 1.1,    # 绽放期：效率重要
                        "growth": 1.0,
                    },
                    "fruit": {
                        "autonomy": 0.8,      # 结果期：少冒风险
                        "honesty": 1.1,       # 结果期：诚实总结
                        "competence": 1.0,
                        "efficiency": 1.2,    # 结果期：追求效率
                        "growth": 0.7,        # 结果期：完成优先
                    },
                }
                phase_modifier = phase_modifiers.get(phase, {}).get(value.name, 1.0)
            
            # 学习调制（暂时固定为 1.0，后续由 Learning 层更新）
            learning_modifier = 1.0
            
            # 综合计算
            effective[value.name] = base_weight * phase_modifier * learning_modifier
            # 限制在有效范围内
            effective[value.name] = max(0.0, min(1.0, effective[value.name]))
        
        return effective

    def __repr__(self) -> str:
        return f"ValueSystem(values={len(self.values)}, principles={len(self.principles)})"
