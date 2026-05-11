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


def create_unified_tool_registry() -> UnifiedToolRegistry:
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
    
    # 記憶系統
    registry.register(
        name="memory_query",
        func=_tool_memory_query,
        description="查詢記憶系統",
        zone=PermissionZone.A,
        risk_level="safe",
        optional_params={"query_type": "stats", "keyword": "", "limit": 5},
        category="memory",
    )
    
    registry.register(
        name="self_status",
        func=_tool_self_status,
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
    return original_tool_shell(params["command"], params.get("timeout", 30))


def _tool_file_reader(params):
    """讀取文件"""
    from core.tools import tool_file_reader as original
    return original(params["path"], params.get("offset", 0), params.get("limit", 500))


def _tool_file_writer(params):
    """寫入文件"""
    from core.tools import tool_file_writer as original
    return original(params["path"], params["content"], params.get("append", False))


def _tool_list_dir(params):
    """列出目錄"""
    from core.tools import tool_list_dir as original
    return original(params["path"])


def _tool_memory_query(params):
    """查詢記憶"""
    # 存根：需要傳入 agent 實例
    return "[Memory] 功能尚未完全集成"


def _tool_self_status(params):
    """自身狀態"""
    # 存根：需要傳入 agent 實例
    return "[Status] 功能尚未完全集成"


def _tool_calculator(params):
    """計算"""
    try:
        result = eval(params["expression"])
        return f"{params['expression']} = {result}"
    except Exception as e:
        return f"[Error] {e}"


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
    # 存根：實際實現需要 web 搜尋 API
    return f"[Search] 搜尋結果: {params['query']}"


def _tool_web_fetch(params):
    """抓取網頁"""
    # 存根：實際實現需要 HTTP 客戶端
    return f"[Fetch] 已抓取: {params['url']}"


def _tool_delete_file(params):
    """刪除檔案"""
    from pathlib import Path
    import os
    
    file_path = Path(params["path"]).resolve()
    
    # 安全檢查
    dangerous_paths = ["C:\\Windows", "C:\\Program Files", "/etc", "/usr", "/bin", "/sbin"]
    for dangerous in dangerous_paths:
        if str(file_path).startswith(dangerous):
            return f"[Safety] 無法刪除系統目錄: {file_path}"
    
    try:
        os.remove(file_path)
        return f"[Success] 已刪除: {file_path}"
    except Exception as e:
        return f"[Error] {e}"


if __name__ == "__main__":
    # 測試遷移
    registry = create_unified_tool_registry()
    
    print("=== 統一工具註冊表 ===")
    print(f"已註冊 {len(registry.list_available())} 個工具\n")
    
    # 列出所有工具
    for tool in registry.list_available():
        print(f"  {tool['name']}: {tool['description']}")
        print(f"    Zone: {tool['zone']}, Risk: {tool['risk']}, Category: {tool['category']}\n")
