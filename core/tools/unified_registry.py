"""
ClawOS Unified Tool Framework v2.0
====================================

統一的工具管理系統：整合多個工具源、權限檢查、與授權機制。

核心特性：
- 統一的工具註冊與執行接口
- 分層權限系統（Zone A/B/C）
- 授權請求與回調機制
- 工具目錄與發現
- 執行日誌與審計

Author: Claw
Version: 2.0.0
"""

import logging
import time
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from collections import defaultdict

logger = logging.getLogger("claw.tools.unified")


class PermissionZone(Enum):
    """權限區域"""
    A = "autonomous"   # 自主區 - 不需要確認
    B = "confirmation" # 確認區 - 需要日誌/確認
    C = "restricted"   # 禁區 - 需要明確授權


@dataclass
class ToolSpec:
    """工具規格"""
    name: str
    description: str
    zone: PermissionZone
    risk_level: str  # safe, low, medium, high, critical
    required_params: List[str] = field(default_factory=list)
    optional_params: Dict[str, Any] = field(default_factory=dict)
    category: str = "general"


@dataclass
class ToolResult:
    """工具執行結果"""
    success: bool
    result: Any = None
    error: Optional[str] = None
    zone: PermissionZone = PermissionZone.A
    execution_time: float = 0.0
    auth_required: bool = False
    auth_reason: Optional[str] = None


@dataclass
class AuthorizationRequest:
    """授權請求"""
    tool_name: str
    params: Dict[str, Any]
    reason: str
    zone: PermissionZone
    timestamp: float = field(default_factory=time.time)
    approved: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[float] = None


class ToolHandler:
    """工具處理器包裝"""
    
    def __init__(self, func: Callable, spec: ToolSpec):
        self.func = func
        self.spec = spec
        self.execution_count = 0
        self.last_execution: Optional[float] = None
    
    def execute(self, params: Dict[str, Any]) -> Any:
        """執行工具"""
        self.execution_count += 1
        self.last_execution = time.time()
        return self.func(params)


class AuthorizationManager:
    """授權管理器"""
    
    def __init__(self):
        self.requests: List[AuthorizationRequest] = []
        self.approvals: Dict[str, bool] = {}  # tool_name -> approved
        self.approval_callback: Optional[Callable] = None
    
    def request_authorization(
        self,
        tool_name: str,
        params: Dict[str, Any],
        reason: str,
        zone: PermissionZone,
    ) -> AuthorizationRequest:
        """請求授權"""
        req = AuthorizationRequest(
            tool_name=tool_name,
            params=params,
            reason=reason,
            zone=zone,
        )
        self.requests.append(req)
        
        logger.warning(
            f"[Auth] 授權請求: {tool_name} ({zone.value}) - {reason}"
        )
        
        # 如果有回調，觸發它（可用於 UI 確認）
        if self.approval_callback:
            result = self.approval_callback(req)
            if result:
                self.approve_request(req.tool_name)
        
        return req
    
    def approve_request(self, tool_name: str, approved_by: str = "system") -> bool:
        """批准請求"""
        for req in self.requests:
            if req.tool_name == tool_name and not req.approved:
                req.approved = True
                req.approved_by = approved_by
                req.approved_at = time.time()
                self.approvals[tool_name] = True
                logger.info(f"[Auth] 批准: {tool_name} (by {approved_by})")
                return True
        return False
    
    def is_approved(self, tool_name: str) -> bool:
        """檢查是否已批准"""
        return self.approvals.get(tool_name, False)
    
    def set_callback(self, callback: Callable) -> None:
        """設置授權回調（用於 UI 或外部確認）"""
        self.approval_callback = callback


class UnifiedToolRegistry:
    """
    統一工具註冊表 v2.0。
    
    整合多個工具源，提供統一的執行、權限與授權接口。
    """
    
    def __init__(self):
        self._specs: Dict[str, ToolSpec] = {}
        self._handlers: Dict[str, ToolHandler] = {}
        self._auth_manager = AuthorizationManager()
        self._execution_log: List[Dict[str, Any]] = []
        self._category_index: Dict[str, List[str]] = defaultdict(list)
    
    def register(
        self,
        name: str,
        func: Callable,
        description: str,
        zone: PermissionZone = PermissionZone.A,
        risk_level: str = "safe",
        required_params: Optional[List[str]] = None,
        optional_params: Optional[Dict[str, Any]] = None,
        category: str = "general",
    ) -> None:
        """註冊工具"""
        spec = ToolSpec(
            name=name,
            description=description,
            zone=zone,
            risk_level=risk_level,
            required_params=required_params or [],
            optional_params=optional_params or {},
            category=category,
        )
        
        self._specs[name] = spec
        self._handlers[name] = ToolHandler(func, spec)
        self._category_index[category].append(name)
        
        logger.info(
            f"[Tools] 已註冊: {name} ({zone.value}, risk={risk_level})"
        )
    
    def execute(
        self,
        name: str,
        params: Dict[str, Any],
        auto_approve_zone_a: bool = True,
    ) -> ToolResult:
        """
        執行工具（完整的權限檢查 + 執行流程）。
        """
        start_time = time.time()
        
        # 1. 檢查工具是否存在
        spec = self._specs.get(name)
        if not spec:
            return ToolResult(
                success=False,
                error=f"未知工具: {name}",
                execution_time=time.time() - start_time,
            )
        
        # 2. 參數驗證
        param_error = self._validate_params(spec, params)
        if param_error:
            return ToolResult(
                success=False,
                error=param_error,
                zone=spec.zone,
                execution_time=time.time() - start_time,
            )
        
        # 3. 權限檢查與授權流程
        auth_result = self._check_authorization(spec, params)
        if auth_result["blocked"]:
            return ToolResult(
                success=False,
                error=auth_result["error"],
                zone=spec.zone,
                auth_required=True,
                auth_reason=auth_result["reason"],
                execution_time=time.time() - start_time,
            )
        
        # 4. 執行工具
        try:
            handler = self._handlers[name]
            result = handler.execute(params)
            
            execution_time = time.time() - start_time

            if isinstance(result, dict) and "success" in result:
                success = bool(result.get("success"))
                payload = result.get("result")
                error = result.get("error")
                self._log_execution(name, params, success, payload or error, execution_time, spec.zone)
                return ToolResult(
                    success=success,
                    result=payload,
                    error=error,
                    zone=spec.zone,
                    execution_time=execution_time,
                )
            
            # 5. 記錄執行
            self._log_execution(name, params, True, result, execution_time, spec.zone)
            
            return ToolResult(
                success=True,
                result=result,
                zone=spec.zone,
                execution_time=execution_time,
            )
        
        except Exception as e:
            execution_time = time.time() - start_time
            self._log_execution(name, params, False, str(e), execution_time, spec.zone)
            
            return ToolResult(
                success=False,
                error=f"{type(e).__name__}: {str(e)}",
                zone=spec.zone,
                execution_time=execution_time,
            )
    
    def _validate_params(self, spec: ToolSpec, params: Dict[str, Any]) -> Optional[str]:
        """驗證參數"""
        for required in spec.required_params:
            if required not in params or params[required] is None:
                return f"缺少必要參數: {required}"
        return None
    
    def _check_authorization(self, spec: ToolSpec, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        檢查授權。
        
        返回:
            {
                "blocked": bool,  # 是否應阻止執行
                "error": str,     # 錯誤信息
                "reason": str,    # 原因說明
            }
        """
        if spec.zone == PermissionZone.A:
            # Zone A：自主執行，無需授權
            return {"blocked": False, "error": "", "reason": ""}
        
        elif spec.zone == PermissionZone.B:
            # Zone B：確認區 - 記錄並執行
            logger.info(
                f"[Auth] Zone B 工具執行: {spec.name} "
                f"(已記錄，風險={spec.risk_level})"
            )
            return {"blocked": False, "error": "", "reason": ""}
        
        elif spec.zone == PermissionZone.C:
            # Zone C：禁區 - 需要明確授權
            reason = f"Zone C 工具需要授權: {spec.name} (風險={spec.risk_level})"
            
            # 檢查是否已獲得批准
            if self._auth_manager.is_approved(spec.name):
                logger.info(f"[Auth] Zone C 工具已授權: {spec.name}")
                return {"blocked": False, "error": "", "reason": ""}
            
            # 請求授權
            self._auth_manager.request_authorization(
                tool_name=spec.name,
                params=params,
                reason=reason,
                zone=spec.zone,
            )
            
            # 預設拒絕（除非外部批准）
            return {
                "blocked": True,
                "error": f"工具 {spec.name} 在禁區，需要明確授權",
                "reason": reason,
            }
        
        return {"blocked": False, "error": "", "reason": ""}
    
    def _log_execution(
        self,
        tool_name: str,
        params: Dict[str, Any],
        success: bool,
        result: Any,
        execution_time: float,
        zone: PermissionZone,
    ) -> None:
        """記錄執行"""
        entry = {
            "tool": tool_name,
            "timestamp": time.time(),
            "success": success,
            "execution_time": execution_time,
            "zone": zone.value,
            "result_preview": str(result)[:200] if result else None,
        }
        self._execution_log.append(entry)
        
        if len(self._execution_log) > 10000:
            self._execution_log = self._execution_log[-5000:]
    
    def get_tool_spec(self, name: str) -> Optional[ToolSpec]:
        """獲取工具規格"""
        return self._specs.get(name)
    
    def list_tools(
        self,
        zone: Optional[PermissionZone] = None,
        category: Optional[str] = None,
    ) -> List[ToolSpec]:
        """列出工具"""
        tools = list(self._specs.values())
        
        if zone:
            tools = [t for t in tools if t.zone == zone]
        
        if category:
            tools = [t for t in tools if t.category == category]
        
        return tools
    
    def list_available(self) -> List[Dict[str, Any]]:
        """列出所有可用工具的摘要"""
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "zone": spec.zone.value,
                "risk": spec.risk_level,
                "category": spec.category,
                "has_handler": spec.name in self._handlers,
            }
            for spec in self._specs.values()
        ]
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """獲取執行統計"""
        if not self._execution_log:
            return {"total": 0}
        
        successful = sum(1 for e in self._execution_log if e["success"])
        failed = len(self._execution_log) - successful
        avg_time = sum(e["execution_time"] for e in self._execution_log) / len(self._execution_log)
        
        zone_counts = defaultdict(int)
        for entry in self._execution_log:
            zone_counts[entry["zone"]] += 1
        
        return {
            "total_executions": len(self._execution_log),
            "successful": successful,
            "failed": failed,
            "avg_execution_time": avg_time,
            "by_zone": dict(zone_counts),
        }
    
    def get_authorization_manager(self) -> AuthorizationManager:
        """獲取授權管理器（用於外部集成）"""
        return self._auth_manager
    
    def get_execution_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """獲取執行日誌"""
        return self._execution_log[-limit:]
