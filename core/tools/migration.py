"""
Tool Migration Guide: 舊系統 → 統一框架
========================================

這個文件展示如何將現有的工具系統遷移到新的統一框架。

遷移步驟：
1. 從 core/tools/__init__.py 的工具函數提取
2. 使用 UnifiedToolRegistry 重新註冊
3. 更新 autonomous_loop 以使用新框架
"""

from core.tools.unified_registry import UnifiedToolRegistry, PermissionZone
import logging

logger = logging.getLogger("claw.tools.migration")


def create_unified_tool_registry(agent=None) -> UnifiedToolRegistry:
    """
    創建統一工具註冊表，將所有工具遷移到新框架。
    """
    registry = UnifiedToolRegistry()
    
    # ── 從 core/tools/__init__.py 遷移的工具 ──
    
    # Shell 執行
    registry.register(
        name="shell_exec",
        func=_tool_shell,
        description="執行系統命令（受限於安全檢查）",
        zone=PermissionZone.C,
        risk_level="critical",
        required_params=["command"],
        category="system",
    )
    
    # 文件操作
    registry.register(
        name="file_reader",
        func=_tool_file_reader,
        description="讀取文件內容",
        zone=PermissionZone.A,
        risk_level="safe",
        required_params=["path"],
        optional_params={"offset": 0, "limit": 500},
        category="file",
    )
    
    registry.register(
        name="file_writer",
        func=_tool_file_writer,
        description="寫入文件",
        zone=PermissionZone.A,
        risk_level="low",
        required_params=["path", "content"],
        optional_params={"append": False},
        category="file",
    )
    
    registry.register(
        name="list_dir",
        func=_tool_list_dir,
        description="列出目錄內容",
        zone=PermissionZone.A,
        risk_level="safe",
        required_params=["path"],
        category="file",
    )

    registry.register(
        name="ensure_dir",
        func=_tool_ensure_dir,
        description="確保目標文件的父目錄存在",
        zone=PermissionZone.A,
        risk_level="safe",
        required_params=["path"],
        category="file",
    )
    
    # 記憶系統
    registry.register(
        name="memory_query",
        func=lambda params: _tool_memory_query(params, agent),
        description="查詢記憶系統",
        zone=PermissionZone.A,
        risk_level="safe",
        optional_params={"query_type": "stats", "keyword": "", "limit": 5},
        category="memory",
    )
    
    registry.register(
        name="self_status",
        func=lambda params: _tool_self_status(params, agent),
        description="查詢自身狀態",
        zone=PermissionZone.A,
        risk_level="safe",
        category="self",
    )
    
    # 工具類
    registry.register(
        name="calculator",
        func=_tool_calculator,
        description="數學計算",
        zone=PermissionZone.A,
        risk_level="safe",
        required_params=["expression"],
        category="utility",
    )
    
    registry.register(
        name="get_time",
        func=_tool_get_time,
        description="獲取當前時間",
        zone=PermissionZone.A,
        risk_level="safe",
        category="utility",
    )
    
    registry.register(
        name="system_info",
        func=_tool_system_info,
        description="獲取系統信息",
        zone=PermissionZone.A,
        risk_level="safe",
        category="system",
    )
    
    # 網路工具（Zone B）
    registry.register(
        name="web_search",
        func=_tool_web_search,
        description="網路搜索",
        zone=PermissionZone.B,
        risk_level="medium",
        required_params=["query"],
        optional_params={"max_results": 8},
        category="web",
    )
    
    registry.register(
        name="web_fetch",
        func=_tool_web_fetch,
        description="抓取網頁內容",
        zone=PermissionZone.B,
        risk_level="medium",
        required_params=["url"],
        optional_params={"max_length": 15000},
        category="web",
    )
    
    # 刪除檔案（Zone C）
    registry.register(
        name="delete_file",
        func=_tool_delete_file,
        description="刪除檔案",
        zone=PermissionZone.C,
        risk_level="critical",
        required_params=["path"],
        category="file",
    )
    
    logger.info("[Migration] 所有工具已遷移到統一框架")
    return registry


# ── 工具實現的存根（實際實現來自 core/tools/__init__.py） ──

def _tool_shell(params):
    """Shell 命令執行"""
    from core.tools import tool_shell as original_tool_shell
    return _text_tool_result(original_tool_shell(params["command"], params.get("timeout", 30)))


def _tool_file_reader(params):
    """讀取文件"""
    from core.tools import tool_file_reader as original
    return _text_tool_result(original(params["path"], params.get("offset", 0), params.get("limit", 500)))


def _tool_file_writer(params):
    """寫入文件"""
    from core.tools import tool_file_writer as original
    return _text_tool_result(original(params["path"], params["content"], params.get("append", False)))


def _tool_list_dir(params):
    """列出目錄"""
    from core.tools import tool_list_dir as original
    return _text_tool_result(original(params["path"]))


def _tool_ensure_dir(params):
    """確保目標文件的父目錄存在"""
    from pathlib import Path
    try:
        path = Path(params["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        return {"success": True, "result": f"[OK] ensured directory: {path.parent}"}
    except Exception as e:
        return {"success": False, "error": f"[Error] {type(e).__name__}: {e}"}


def _tool_memory_query(params, agent=None):
    """查詢記憶"""
    if agent is None or not hasattr(agent, "memory"):
        return {"success": False, "error": "memory_query 需要 agent.memory 注入"}

    query = params.get("query") or params.get("keyword")
    if query:
        results = agent.memory.recall(query, limit=params.get("limit", 5))
        return {
            "success": True,
            "result": [item.__dict__ for item in results],
        }
    return {"success": True, "result": agent.memory.status()}


def _tool_self_status(params, agent=None):
    """自身狀態"""
    if agent is None or not hasattr(agent, "identity"):
        return {"success": False, "error": "self_status 需要 agent 注入"}

    return {
        "success": True,
        "result": {
            "identity": agent.identity.get_summary(),
            "queued_tasks": len(getattr(agent, "_task_queue", [])),
            "tools": len(agent.tools.list_available()) if hasattr(agent, "tools") else 0,
        },
    }


def _tool_calculator(params):
    """計算"""
    from core.tools import tool_calculator as original
    return _text_tool_result(original(params["expression"]))


def _tool_get_time(params):
    """獲取時間"""
    from datetime import datetime
    return datetime.now().isoformat()


def _tool_system_info(params):
    """系統信息"""
    import platform
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "processor": platform.processor(),
    }


def _tool_web_search(params):
    """網路搜索"""
    from core.tools import tool_web_search as original
    return _text_tool_result(original(params["query"], params.get("max_results", 8)))


def _tool_web_fetch(params):
    """抓取網頁"""
    from core.tools import tool_web_fetch as original
    return _text_tool_result(original(params["url"], params.get("max_length", 15000)))


def _tool_delete_file(params):
    """刪除檔案"""
    from pathlib import Path
    import os
    
    file_path = Path(params["path"]).resolve()
    
    # 安全檢查
    dangerous_paths = ["C:\\Windows", "C:\\Program Files", "/etc", "/usr", "/bin", "/sbin"]
    for dangerous in dangerous_paths:
        if str(file_path).startswith(dangerous):
            return {"success": False, "error": f"[Safety] 無法刪除系統目錄: {file_path}"}
    
    try:
        os.remove(file_path)
        return {"success": True, "result": f"[Success] 已刪除: {file_path}"}
    except Exception as e:
        return {"success": False, "error": f"[Error] {e}"}


def _text_tool_result(text):
    """Convert legacy text tools into structured success/failure results."""
    error_prefixes = (
        "[Error]",
        "[Safety Block]",
        "[Permission Error]",
        "[Timeout]",
        "[Read Error]",
        "[Write Error]",
    )
    if isinstance(text, str) and text.startswith(error_prefixes):
        return {"success": False, "error": text}
    return {"success": True, "result": text}


if __name__ == "__main__":
    # 測試遷移
    registry = create_unified_tool_registry()
    
    print("=== 統一工具註冊表 ===")
    print(f"已註冊 {len(registry.list_available())} 個工具\n")
    
    # 列出所有工具
    for tool in registry.list_available():
        print(f"  {tool['name']}: {tool['description']}")
        print(f"    Zone: {tool['zone']}, Risk: {tool['risk']}, Category: {tool['category']}\n")
