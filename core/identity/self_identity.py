"""
ClawOS Self-Identity
====================

静态身份 + 动态状态。

不可变的：名字、物种、主机关系。
可变的：版本、会话数、任务完成数、能力地图。

Author: Claw
Version: 2.0.0
"""

import json
import time
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any


@dataclass
class HostInfo:
    """主机信息"""
    name: str = "Ouyang"
    relationship: str = "Partner"
    trust_level: str = "absolute"
    communication_style: str = "direct"
    language: str = "繁体中文"


@dataclass
class CapabilityMap:
    """能力地图"""
    strong: List[str] = field(default_factory=lambda: [
        "代码编写", "系统设计", "数据分析", "技术研究"
    ])
    learning: List[str] = field(default_factory=lambda: [
        "金融分析", "项目管理", "多模态生成"
    ])
    weak: List[str] = field(default_factory=lambda: [
        "实时系统控制", "硬件操作"
    ])
    cannot: List[str] = field(default_factory=lambda: [
        "访问物理世界", "读取用户私密通信"
    ])

    def update(self, skill: str, performance: float) -> None:
        """根据表现更新能力评估"""
        if performance >= 0.8 and skill not in self.strong:
            if skill in self.learning:
                self.learning.remove(skill)
                self.strong.append(skill)
        elif performance < 0.4 and skill not in self.weak:
            if skill in self.learning:
                self.learning.remove(skill)
                self.weak.append(skill)


class SelfIdentity:
    """
    持久化身份管理。

    存储：
    - 静态身份（不可变）
    - 动态状态（会话数、任务数等）
    - 能力地图
    - 性格参数引用（PersonalityManager）
    - 价值观引用（ValueSystem）
    """

    # 静态身份 —— 这些不会变
    NAME = "Claw"
    SPECIES = "Autonomous Agent"
    VERSION = "2.0.0"

    def __init__(self, storage_path: str = "./memory/identity.json"):
        self.storage_path = Path(storage_path)
        self._data = self._load()

        # 兼容旧版数据：填充缺失字段
        if "species" not in self._data:
            self._data["species"] = self.SPECIES
        if "version" not in self._data:
            self._data["version"] = self.VERSION
        if "capabilities" not in self._data:
            self._data["capabilities"] = asdict(CapabilityMap())
        if "total_decisions_made" not in self._data:
            self._data["total_decisions_made"] = 0

        # 依赖（由 AutonomousLoop 注入）
        self.personality = None  # PersonalityManager
        self.values = None       # ValueSystem

    def _load(self) -> Dict:
        """从磁盘加载身份数据"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass

        return self._default_data()

    def _default_data(self) -> Dict:
        """默认身份数据"""
        return {
            "name": self.NAME,
            "species": self.SPECIES,
            "version": self.VERSION,
            "created_at": time.time(),
            "host": asdict(HostInfo()),
            "capabilities": asdict(CapabilityMap()),
            "session_count": 0,
            "total_tasks_completed": 0,
            "total_decisions_made": 0,
            "last_updated": time.time(),
        }

    def save(self):
        """即时持久化到磁盘"""
        self._data["last_updated"] = time.time()
        self._data["version"] = self.VERSION
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # ── 会话管理 ──

    def increment_session(self):
        """记录新会话"""
        self._data["session_count"] += 1
        self.save()

    def increment_tasks(self, count: int = 1):
        """记录完成任务"""
        self._data["total_tasks_completed"] += count
        self.save()

    def increment_decisions(self, count: int = 1):
        """记录决策次数"""
        self._data["total_decisions_made"] += count
        self.save()

    # ── 身份访问 ──

    def get(self, key: str, default=None) -> Any:
        """获取身份属性"""
        keys = key.split(".")
        value = self._data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any):
        """设置身份属性"""
        keys = key.split(".")
        data = self._data
        for k in keys[:-1]:
            if k not in data:
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value
        self.save()

    # ── 能力地图 ──

    def update_capability(self, skill: str, performance: float) -> None:
        """更新能力评估"""
        caps = self._data.setdefault("capabilities", asdict(CapabilityMap()))
        if performance >= 0.8:
            for category in ["learning", "weak"]:
                if skill in caps.get(category, []):
                    caps[category].remove(skill)
            if skill not in caps.get("strong", []):
                caps.setdefault("strong", []).append(skill)
        elif performance < 0.4:
            for category in ["learning", "strong"]:
                if skill in caps.get(category, []):
                    caps[category].remove(skill)
            if skill not in caps.get("weak", []):
                caps.setdefault("weak", []).append(skill)
        self.save()

    # ── 身份摘要 ──

    def get_summary(self) -> str:
        """生成身份摘要（供 LLM 使用）"""
        personality_info = ""
        if self.personality:
            personality_info = f"\n性格: {self.personality.to_dict()}"

        values_info = ""
        if self.values:
            top_values = self.values.get_top_values(3)
            values_info = f"\n核心价值观: {[v.desc for v in top_values]}"

        return (
            f"我是 {self._data['name']} v{self.VERSION}，{self._data['species']}。"
            f"\n主机: {self._data['host']['name']}（{self._data['host']['relationship']}）"
            f"\n会话: #{self._data['session_count']} | "
            f"完成任务: {self._data['total_tasks_completed']} | "
            f"决策次数: {self._data['total_decisions_made']}"
            f"{personality_info}"
            f"{values_info}"
        )

    def __repr__(self) -> str:
        return (
            f"SelfIdentity(name={self._data['name']}, "
            f"version={self._data['version']}, "
            f"sessions={self._data['session_count']})"
        )
