"""
ClawOS Tool Registry
=====================

工具注册表 —— 动态加载、权限检查、统一接口。

Author: Claw
Version: 2.0.0
"""

import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger("claw.tools")


class PermissionZone(Enum):
    """权限区域"""
    A = "autonomous"   # 自主区 - 不需要确认
    B = "confirmation" # 确认区 - 需要日志/确认
    C = "restricted"   # 禁区 - 需要明确授权


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    result: Any = None
    error: Optional[str] = None
    zone: PermissionZone = PermissionZone.A
    execution_time: float = 0.0


@dataclass
class ToolSpec:
    """工具规格"""
    name: str
    description: str
    zone: PermissionZone
    risk_level: str  # safe, low, medium, high, critical
    required_params: List[str] = field(default_factory=list)
    optional_params: Dict[str, Any] = field(default_factory=dict)


# 预定义工具规格
BUILTIN_TOOLS = {
    "file_reader": ToolSpec(
        name="file_reader", description="读取文件内容",
        zone=PermissionZone.A, risk_level="safe",
        required_params=["path"],
    ),
    "file_writer": ToolSpec(
        name="file_writer", description="写入文件",
        zone=PermissionZone.A, risk_level="low",
        required_params=["path", "content"],
    ),
    "list_dir": ToolSpec(
        name="list_dir", description="列出目录",
        zone=PermissionZone.A, risk_level="safe",
        required_params=["path"],
    ),
    "memory_query": ToolSpec(
        name="memory_query", description="查询记忆",
        zone=PermissionZone.A, risk_level="safe",
        required_params=["query"],
    ),
    "self_status": ToolSpec(
        name="self_status", description="自身状态",
        zone=PermissionZone.A, risk_level="safe",
    ),
    "calculator": ToolSpec(
        name="calculator", description="数学计算",
        zone=PermissionZone.A, risk_level="safe",
        required_params=["expression"],
    ),
    "get_time": ToolSpec(
        name="get_time", description="获取时间",
        zone=PermissionZone.A, risk_level="safe",
    ),
    "system_info": ToolSpec(
        name="system_info", description="系统信息",
        zone=PermissionZone.A, risk_level="safe",
    ),
    "web_search": ToolSpec(
        name="web_search", description="网络搜索",
        zone=PermissionZone.B, risk_level="medium",
        required_params=["query"],
    ),
    "web_fetch": ToolSpec(
        name="web_fetch", description="抓取网页",
        zone=PermissionZone.B, risk_level="medium",
        required_params=["url"],
    ),
    "shell_exec": ToolSpec(
        name="shell_exec", description="执行命令",
        zone=PermissionZone.C, risk_level="critical",
        required_params=["command"],
    ),
    "delete_file": ToolSpec(
        name="delete_file", description="删除文件",
        zone=PermissionZone.C, risk_level="critical",
        required_params=["path"],
    ),
}


class ToolRegistry:
    """
    工具注册表。

    统一管理所有工具，提供权限检查和执行接口。
    """

    def __init__(self):
        self._specs: Dict[str, ToolSpec] = dict(BUILTIN_TOOLS)
        self._handlers: Dict[str, Callable] = {}

    def register(self, spec: ToolSpec, handler: Callable) -> None:
        """注册工具"""
        self._specs[spec.name] = spec
        self._handlers[spec.name] = handler
        logger.info(f"[Tools] 注册: {spec.name} (Zone {spec.zone.value})")

    def execute(self, name: str, params: Dict[str, Any]) -> ToolResult:
        """执行工具（自动检查权限）"""
        import time
        start = time.time()

        spec = self._specs.get(name)
        if not spec:
            return ToolResult(success=False, error=f"未知工具: {name}")

        # 权限检查
        if spec.zone == PermissionZone.C:
            logger.warning(f"[Tools] Zone C 工具调用: {name} (需要确认)")
            # 在自主模式下，Zone C 工具需要特殊处理
            return ToolResult(
                success=False,
                error=f"工具 {name} 在禁区，需要明确授权",
                zone=spec.zone,
            )

        if spec.zone == PermissionZone.B:
            logger.info(f"[Tools] Zone B 工具调用: {name} (已记录)")

        # 参数验证
        for param in spec.required_params:
            if param not in params or params[param] is None:
                return ToolResult(
                    success=False,
                    error=f"缺少必要参数: {param}",
                    zone=spec.zone,
                )

        # 执行
        handler = self._handlers.get(name)
        if handler:
            try:
                result = handler(params)
                exec_time = time.time() - start
                if isinstance(result, dict) and "success" in result:
                    return ToolResult(
                        success=result["success"],
                        result=result.get("result"),
                        error=result.get("error"),
                        zone=spec.zone,
                        execution_time=exec_time,
                    )
                return ToolResult(
                    success=True, result=result,
                    zone=spec.zone, execution_time=exec_time,
                )
            except Exception as e:
                return ToolResult(
                    success=False, error=str(e),
                    zone=spec.zone, execution_time=time.time() - start,
                )

        return ToolResult(
            success=False,
            error=f"工具 {name} 没有注册处理器",
            zone=spec.zone,
        )

    def get_spec(self, name: str) -> Optional[ToolSpec]:
        """获取工具规格"""
        return self._specs.get(name)

    def list_tools(self, zone: Optional[PermissionZone] = None) -> List[ToolSpec]:
        """列出工具"""
        tools = list(self._specs.values())
        if zone:
            tools = [t for t in tools if t.zone == zone]
        return tools

    def list_available(self) -> List[Dict[str, Any]]:
        """列出可用工具（含处理器状态的）"""
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "zone": spec.zone.value,
                "risk": spec.risk_level,
                "has_handler": spec.name in self._handlers,
            }
            for spec in self._specs.values()
        ]
