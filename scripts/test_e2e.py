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

def test_file_creation():
    print("=" * 50)
    print("End-to-End File Creation Test")
    print("=" * 50)
    
    claw = AutonomousClaw()
    
    # Test file_writer
    result = claw._action_file_writer({
        "path": "./memory/test_output.txt",
        "content": "Hello from ClawOS!\nThis file was created autonomously.\n"
    })
    assert result["success"], f"File write failed: {result.get('error')}"
    print(f"[OK] File written: {result['result']}")
    
    # Test file_reader
    result = claw._action_file_reader({"path": "./memory/test_output.txt"})
    assert result["success"], f"File read failed: {result.get('error')}"
    assert "Hello from ClawOS" in result["result"]
    print(f"[OK] File read: {len(result['result'])} chars")
    
    # Test list_dir
    result = claw._action_list_dir({"path": "./memory"})
    assert result["success"], f"List dir failed: {result.get('error')}"
    print(f"[OK] Listed {len(result['result'])} items in memory/")
    
    # Test system_info
    result = claw._action_system_info({})
    assert result["success"]
    print(f"[OK] System: {result['result']['system']} {result['result']['release']}")
    
    # Test get_time
    result = claw._action_get_time({})
    assert result["success"]
    print(f"[OK] Time: {result['result']['iso']}")
    
    # Test calculator
    result = claw._action_calculator({"expression": "2 + 3 * 4"})
    assert result["success"]
    assert result["result"] == 14
    print(f"[OK] Calculator: 2 + 3 * 4 = {result['result']}")
    
    # Test self_status
    result = claw._action_self_status({})
    assert result["success"]
    print(f"[OK] Status: {result['result']['name']} v{result['result']['version']}")
    
    # Test verify
    result = claw._action_verify({"path": "./memory/test_output.txt"})
    assert result["success"]
    print(f"[OK] Verified: {result['result']}")
    
    print("=" * 50)
    print("All end-to-end tests passed!")
    print("=" * 50)

if __name__ == "__main__":
    test_file_creation()
