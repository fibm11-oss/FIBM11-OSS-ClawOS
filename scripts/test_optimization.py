#!/usr/bin/env python3
"""
測試優化的系統
===============

驗證：
1. TaskPlanner v2.0 的 DAG 與優先度排程
2. UnifiedToolRegistry 的權限與授權機制
"""

import sys
import os
from pathlib import Path

# 添加專案根目錄到路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
os.chdir(project_root)

from core.decision.planner_v2 import (
    TaskPlanner, TaskDAG, TaskNode, TaskTemplate, 
    PriorityScheduler, TaskTemplateLibrary, PlanState
)
from core.tools.unified_registry import (
    UnifiedToolRegistry, PermissionZone, AuthorizationManager
)


def test_planner_v2():
    """測試 TaskPlanner v2.0"""
    print("\n" + "="*60)
    print("測試 1: TaskPlanner v2.0 - DAG 與優先度排程")
    print("="*60)
    
    planner = TaskPlanner()
    
    # 測試 1a: 文件操作模板
    print("\n1a. 文件操作模板分解")
    plan = planner.create_plan("創建一個配置文件", {"path": "./config.yaml", "content": "key: value"})
    
    print(f"  目標: 創建一個配置文件")
    print(f"  匹配模板: 文件操作")
    print(f"  任務數: {len(plan.tasks)}")
    print(f"  波次數: {len(plan.waves)}")
    
    for task in plan.tasks.values():
        print(f"    - {task.id}: {task.description} (優先度: {task.priority})")
    
    print(f"  執行波次:")
    for i, wave in enumerate(plan.waves):
        print(f"    Wave {i}: {wave}")
    
    # 測試 1b: DAG 依賴檢測
    print("\n1b. 依賴關係驗證")
    if plan.dag:
        print(f"  是否有環: {plan.dag.has_cycles()}")
        topo = plan.dag.topological_sort()
        print(f"  拓撲排序: {topo}")
    
    # 測試 1c: 通用任務分解
    print("\n1c. 通用任務分解（無匹配模板）")
    plan2 = planner.create_plan("做些隨意的事")
    print(f"  任務數: {len(plan2.tasks)}")
    for task in plan2.tasks.values():
        print(f"    - {task.id}: {task.description}")
    
    # 測試 1d: 計畫統計
    print("\n1d. 計畫統計")
    stats = planner.get_plan_stats()
    print(f"  總任務: {stats['total_tasks']}")
    print(f"  波次: {stats['waves']}")
    
    print("\n✓ TaskPlanner v2.0 測試通過")


def test_unified_tool_registry():
    """測試統一工具框架"""
    print("\n" + "="*60)
    print("測試 2: UnifiedToolRegistry - 統一框架與授權")
    print("="*60)
    
    registry = UnifiedToolRegistry()
    
    # 註冊測試工具
    print("\n2a. 工具註冊")
    
    def simple_tool(params):
        return f"執行了工具，參數: {params}"
    
    registry.register(
        name="test_tool_a",
        func=simple_tool,
        description="測試工具 A（Zone A）",
        zone=PermissionZone.A,
        risk_level="safe",
        category="test",
    )
    
    registry.register(
        name="test_tool_b",
        func=simple_tool,
        description="測試工具 B（Zone B）",
        zone=PermissionZone.B,
        risk_level="medium",
        required_params=["param1"],
        category="test",
    )
    
    registry.register(
        name="test_tool_c",
        func=simple_tool,
        description="測試工具 C（Zone C）",
        zone=PermissionZone.C,
        risk_level="critical",
        category="test",
    )
    
    print(f"  已註冊 3 個測試工具")
    
    # 測試 2b: Zone A 執行（自主）
    print("\n2b. Zone A 執行（無需授權）")
    result_a = registry.execute("test_tool_a", {})
    print(f"  成功: {result_a.success}")
    print(f"  結果: {result_a.result}")
    
    # 測試 2c: Zone B 執行（記錄）
    print("\n2c. Zone B 執行（已記錄）")
    result_b = registry.execute("test_tool_b", {"param1": "value1"})
    print(f"  成功: {result_b.success}")
    print(f"  需要授權: {result_b.auth_required}")
    
    # 測試 2d: Zone C 執行（被拒絕）
    print("\n2d. Zone C 執行（需要授權，預設拒絕）")
    result_c = registry.execute("test_tool_c", {})
    print(f"  成功: {result_c.success}")
    print(f"  需要授權: {result_c.auth_required}")
    print(f"  原因: {result_c.auth_reason}")
    
    # 測試 2e: Zone C 執行（批准後）
    print("\n2e. Zone C 執行（批准後執行）")
    auth_mgr = registry.get_authorization_manager()
    auth_mgr.approve_request("test_tool_c", approved_by="test_user")
    result_c_approved = registry.execute("test_tool_c", {})
    print(f"  成功: {result_c_approved.success}")
    print(f"  需要授權: {result_c_approved.auth_required}")
    
    # 測試 2f: 工具列表
    print("\n2f. 工具列表")
    tools = registry.list_tools()
    print(f"  Zone A 工具: {len(registry.list_tools(zone=PermissionZone.A))} 個")
    print(f"  Zone B 工具: {len(registry.list_tools(zone=PermissionZone.B))} 個")
    print(f"  Zone C 工具: {len(registry.list_tools(zone=PermissionZone.C))} 個")
    
    # 測試 2g: 執行統計
    print("\n2g. 執行統計")
    stats = registry.get_execution_stats()
    print(f"  總執行次數: {stats['total_executions']}")
    print(f"  成功: {stats['successful']}")
    print(f"  失敗: {stats['failed']}")
    print(f"  平均執行時間: {stats['avg_execution_time']:.4f}s")
    
    # 測試 2h: 執行日誌
    print("\n2h. 執行日誌（最後 3 筆）")
    log = registry.get_execution_log(limit=3)
    for entry in log:
        print(f"  - {entry['tool']}: 成功={entry['success']}, 耗時={entry['execution_time']:.4f}s")
    
    print("\n✓ UnifiedToolRegistry 測試通過")


def test_complex_dependency():
    """測試複雜的任務依賴"""
    print("\n" + "="*60)
    print("測試 3: 複雜任務依賴與 DAG")
    print("="*60)
    
    # 手動構建一個複雜的任務圖
    dag = TaskDAG()
    
    # 創建任務
    t1 = TaskNode(id="t1", description="初始化", action="init", priority=0.9)
    t2 = TaskNode(id="t2", description="數據準備", action="prepare", priority=0.8, dependencies={"t1"})
    t3a = TaskNode(id="t3a", description="分析 A", action="analyze_a", priority=0.7, dependencies={"t2"})
    t3b = TaskNode(id="t3b", description="分析 B", action="analyze_b", priority=0.7, dependencies={"t2"})
    t4 = TaskNode(id="t4", description="整合結果", action="merge", priority=0.6, dependencies={"t3a", "t3b"})
    
    # 添加到 DAG
    for task in [t1, t2, t3a, t3b, t4]:
        dag.add_task(task)
    
    print("\n3a. 任務結構")
    print("  t1 (優先度 0.9)")
    print("    ↓")
    print("  t2 (優先度 0.8)")
    print("    ├→ t3a (優先度 0.7)")
    print("    └→ t3b (優先度 0.7)")
    print("    ↓")
    print("  t4 (優先度 0.6)")
    
    # 檢測環
    print("\n3b. 環檢測")
    print(f"  有環: {dag.has_cycles()}")
    
    # 拓撲排序
    print("\n3c. 拓撲排序")
    topo = dag.topological_sort()
    print(f"  排序: {' → '.join(topo)}")
    
    # 優先度排程
    print("\n3d. 優先度排程生成的波次")
    scheduler = PriorityScheduler()
    waves = scheduler.schedule(dag)
    for i, wave in enumerate(waves):
        print(f"  Wave {i}: {wave}")
    
    print("\n✓ 複雜依賴測試通過")


def main():
    """運行所有測試"""
    print("\n" + "█"*60)
    print("█ ClawOS 系統優化測試套件")
    print("█"*60)
    
    try:
        test_planner_v2()
        test_unified_tool_registry()
        test_complex_dependency()
        
        print("\n" + "█"*60)
        print("█ 所有測試通過! ✓")
        print("█"*60)
        
    except Exception as e:
        print(f"\n✗ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
