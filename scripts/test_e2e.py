#!/usr/bin/env python3
"""
ClawOS End-to-End Test
=======================

Tests actual file creation and tool execution.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.autonomous_loop import AutonomousClaw
from core.decision.planner import TaskNode

def test_file_creation():
    print("=" * 50)
    print("End-to-End File Creation Test")
    print("=" * 50)
    
    claw = AutonomousClaw()
    
    # Test file_writer
    result = claw.executor.execute_single(TaskNode(
        id="t_write",
        description="Write test file",
        action="file_writer",
        parameters={
            "path": "./memory/test_output.txt",
            "content": "Hello from ClawOS!\nThis file was created autonomously.\n",
        },
    ))
    assert result.success, f"File write failed: {result.error}"
    print(f"[OK] File written: {result.result}")
    
    # Test file_reader
    result = claw.executor.execute_single(TaskNode(
        id="t_read",
        description="Read test file",
        action="file_reader",
        parameters={"path": "./memory/test_output.txt"},
    ))
    assert result.success, f"File read failed: {result.error}"
    assert "Hello from ClawOS" in result.result
    print(f"[OK] File read: {len(result.result)} chars")
    
    # Test list_dir
    result = claw.tools.execute("list_dir", {"path": "./memory"})
    assert result.success, f"List dir failed: {result.error}"
    print("[OK] Listed memory/")
    
    # Test system_info
    result = claw.tools.execute("system_info", {})
    assert result.success
    print(f"[OK] System: {result.result['system']} {result.result['release']}")
    
    # Test get_time
    result = claw.tools.execute("get_time", {})
    assert result.success
    print(f"[OK] Time: {result.result}")
    
    # Test calculator
    result = claw.tools.execute("calculator", {"expression": "2 + 3 * 4"})
    assert result.success
    assert "14" in result.result
    print(f"[OK] Calculator: {result.result}")
    
    # Test self_status
    result = claw.tools.execute("self_status", {})
    assert result.success
    assert result.result["queued_tasks"] == 0
    print(f"[OK] Status: {result.result['tools']} tools")
    
    # Test verify
    result = claw.executor.execute_single(TaskNode(
        id="t_verify",
        description="Verify test file",
        action="verify",
        parameters={"path": "./memory/test_output.txt"},
    ))
    assert result.success
    print(f"[OK] Verified: {result.result}")

    # Unimplemented actions must not be counted as successful work.
    result = claw.executor.execute_single(TaskNode(
        id="t_placeholder",
        description="Analyze placeholder",
        action="analyze",
        parameters={},
    ))
    assert not result.success
    assert "尚未实现" in result.error
    print(f"[OK] Placeholder rejected: {result.error}")
    
    print("=" * 50)
    print("All end-to-end tests passed!")
    print("=" * 50)

if __name__ == "__main__":
    test_file_creation()
