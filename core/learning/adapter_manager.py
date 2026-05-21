"""
ClawOS Adapter Manager v3.0
============================

LoRA 適配器版本管理器。

功能：
- 適配器註冊 + 版本號
- 激活 / 停用 / 回滾
- 影子模式（新 adapter 先並行對比，確認後切換）
- 自動回滾（效能連續下降時）
- 舊版本自動清理（保留最近 10 個）

Author: Claw + Ouyang
Version: 3.0.0
"""

import json
import logging
import shutil
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger("claw.learning.adapter")


@dataclass
class AdapterInfo:
    """適配器元信息"""
    id: str
    version: int
    path: str
    status: str = "inactive"      # active, inactive, shadow, rolling_back
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    activated_at: Optional[str] = None
    metrics: Dict[str, float] = field(default_factory=dict)
    phase: str = "unknown"        # 創建時的相位
    sample_count: int = 0

    @property
    def is_active(self) -> bool:
        return self.status == "active"

    @property
    def is_shadow(self) -> bool:
        return self.status == "shadow"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "version": self.version,
            "path": self.path,
            "status": self.status,
            "created_at": self.created_at,
            "activated_at": self.activated_at,
            "metrics": self.metrics,
            "phase": self.phase,
            "sample_count": self.sample_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AdapterInfo":
        return cls(
            id=data["id"],
            version=data["version"],
            path=data["path"],
            status=data.get("status", "inactive"),
            created_at=data.get("created_at", ""),
            activated_at=data.get("activated_at"),
            metrics=data.get("metrics", {}),
            phase=data.get("phase", "unknown"),
            sample_count=data.get("sample_count", 0),
        )


class AdapterManager:
    """
    適配器版本管理器。

    提供完整的 LoRA adapter 生命週期管理。
    """

    def __init__(self, storage_path: str = "./memory/learning/adapters",
                 max_adapters: int = 10):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.max_adapters = max_adapters

        # 適配器註冊表
        self._adapters: Dict[str, AdapterInfo] = {}  # id → AdapterInfo
        self._active_adapter_id: Optional[str] = None
        self._shadow_adapter_id: Optional[str] = None
        self._next_version: int = 1

        # 回滾追蹤
        self._consecutive_decline: int = 0
        self._decline_threshold: int = 3
        self._rollback_history: List[Dict[str, Any]] = []

        self._load()
        logger.info(f"[AdapterManager] 初始化 (max={max_adapters}, adapters={len(self._adapters)})")

    def register(self, adapter_path: str, phase: str = "unknown",
                 sample_count: int = 0, metrics: Optional[Dict[str, float]] = None) -> AdapterInfo:
        """註冊新適配器。"""
        version = self._next_version
        self._next_version += 1

        adapter_id = f"adapter_v{version}_{int(time.time())}"
        info = AdapterInfo(
            id=adapter_id,
            version=version,
            path=adapter_path,
            phase=phase,
            sample_count=sample_count,
            metrics=metrics or {},
        )

        self._adapters[adapter_id] = info

        # 進入影子模式
        if self._active_adapter_id:
            info.status = "shadow"
            self._shadow_adapter_id = adapter_id
            logger.info(f"[AdapterManager] 註冊 → 影子模式: {adapter_id}")
        else:
            # 第一個適配器直接激活
            info.status = "active"
            info.activated_at = datetime.now().isoformat()
            self._active_adapter_id = adapter_id
            logger.info(f"[AdapterManager] 註冊 → 直接激活: {adapter_id}")

        self._cleanup_old()
        self._save()
        return info

    def promote_shadow(self, adapter_id: str) -> bool:
        """將影子適配器提升為活躍適配器。"""
        if adapter_id not in self._adapters:
            return False

        shadow = self._adapters[adapter_id]
        if not shadow.is_shadow:
            return False

        # 將當前活躍的適配器標記為 inactive
        if self._active_adapter_id and self._active_adapter_id in self._adapters:
            self._adapters[self._active_adapter_id].status = "inactive"

        # 提升影子適配器
        shadow.status = "active"
        shadow.activated_at = datetime.now().isoformat()
        self._active_adapter_id = adapter_id
        self._shadow_adapter_id = None

        # 重置連續下降計數
        self._consecutive_decline = 0

        logger.info(f"[AdapterManager] 影子→活躍: {adapter_id}")
        self._save()
        return True

    def rollback(self) -> Optional[AdapterInfo]:
        """回滾到上一個非當前版本。"""
        if not self._active_adapter_id:
            logger.warning("[AdapterManager] 無活躍適配器可回滾")
            return None

        # 找到上一個 inactive 版本
        inactive = [
            a for a in self._adapters.values()
            if a.id != self._active_adapter_id and a.status == "inactive"
        ]
        inactive.sort(key=lambda a: a.version, reverse=True)

        if not inactive:
            logger.warning("[AdapterManager] 無可回滾版本")
            return None

        # 回滾
        old_active = self._adapters[self._active_adapter_id]
        old_active.status = "inactive"

        new_active = inactive[0]
        new_active.status = "active"
        new_active.activated_at = datetime.now().isoformat()
        self._active_adapter_id = new_active.id

        # 記錄回滾
        self._rollback_history.append({
            "timestamp": datetime.now().isoformat(),
            "from": old_active.id,
            "to": new_active.id,
        })

        # 保持回滾歷史
        if len(self._rollback_history) > 10:
            self._rollback_history = self._rollback_history[-10:]

        logger.warning(f"[AdapterManager] 回滾: {old_active.id} → {new_active.id}")
        self._save()
        return new_active

    def on_efficacy_decline(self) -> bool:
        """
        記錄效能下降，如果連續下降超過閾值則自動回滾。

        Returns:
            是否觸發了回滾
        """
        self._consecutive_decline += 1

        if self._consecutive_decline >= self._decline_threshold:
            logger.warning(
                f"[AdapterManager] 連續效能下降 {self._consecutive_decline} 次 → 自動回滾"
            )
            self.rollback()
            return True

        return False

    def on_efficacy_improve(self):
        """效能改善時重置下降計數。"""
        self._consecutive_decline = 0

    def get_active(self) -> Optional[AdapterInfo]:
        """獲取當前活躍適配器。"""
        if self._active_adapter_id:
            return self._adapters.get(self._active_adapter_id)
        return None

    def get_shadow(self) -> Optional[AdapterInfo]:
        """獲取當前影子適配器。"""
        if self._shadow_adapter_id:
            return self._adapters.get(self._shadow_adapter_id)
        return None

    def list_all(self) -> List[AdapterInfo]:
        """列出所有適配器（按版本降序）。"""
        sorted_adapters = sorted(
            self._adapters.values(),
            key=lambda a: a.version,
            reverse=True,
        )
        return sorted_adapters

    def _cleanup_old(self):
        """清理舊版本（保留最近 max_adapters 個）。"""
        if len(self._adapters) <= self.max_adapters:
            return

        # 按版本排序，保留最新的
        sorted_adapters = sorted(
            self._adapters.values(),
            key=lambda a: a.version,
            reverse=True,
        )

        to_remove = sorted_adapters[self.max_adapters:]

        for adapter in to_remove:
            if adapter.id == self._active_adapter_id:
                continue  # 不刪除活躍適配器

            # 刪除文件
            adapter_dir = Path(adapter.path)
            if adapter_dir.exists():
                try:
                    shutil.rmtree(adapter_dir)
                except (OSError, shutil.Error) as e:
                    logger.error(f"[AdapterManager] 清理文件失敗 {adapter.path}: {e}")

            # 從註冊表移除
            del self._adapters[adapter.id]
            logger.info(f"[AdapterManager] 清理舊版本: {adapter.id}")

    def get_status(self) -> Dict[str, Any]:
        active = self.get_active()
        shadow = self.get_shadow()

        return {
            "total_adapters": len(self._adapters),
            "active": active.to_dict() if active else None,
            "shadow": shadow.to_dict() if shadow else None,
            "consecutive_decline": self._consecutive_decline,
            "rollback_count": len(self._rollback_history),
            "all_versions": [a.version for a in self.list_all()],
        }

    def _save(self):
        """持久化適配器註冊表。"""
        registry_path = self.storage_path / "registry.json"
        try:
            data = {
                "adapters": {
                    aid: a.to_dict() for aid, a in self._adapters.items()
                },
                "active_id": self._active_adapter_id,
                "shadow_id": self._shadow_adapter_id,
                "next_version": self._next_version,
                "consecutive_decline": self._consecutive_decline,
                "rollback_history": self._rollback_history,
                "timestamp": datetime.now().isoformat(),
            }
            with open(registry_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug(f"[AdapterManager] 註冊表已保存")
        except Exception as e:
            logger.error(f"[AdapterManager] 保存失敗: {e}")

    def _load(self):
        """加載適配器註冊表。"""
        registry_path = self.storage_path / "registry.json"
        if not registry_path.exists():
            return

        try:
            with open(registry_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            for aid, a_data in data.get("adapters", {}).items():
                self._adapters[aid] = AdapterInfo.from_dict(a_data)

            self._active_adapter_id = data.get("active_id")
            self._shadow_adapter_id = data.get("shadow_id")
            self._next_version = data.get("next_version", 1)
            self._consecutive_decline = data.get("consecutive_decline", 0)
            self._rollback_history = data.get("rollback_history", [])

            logger.info(
                f"[AdapterManager] 註冊表已加載 ({len(self._adapters)} 個適配器)"
            )
        except Exception as e:
            logger.error(f"[AdapterManager] 加載失敗: {e}")
