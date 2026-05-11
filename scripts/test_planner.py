#!/usr/bin/env python3
"""
Test script for ClawOS Planner
==============================

Verifies the FSM planner works correctly.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.planner import PlannerFSM, PlanState

def test_planner():
    planner = PlannerFSM()
    
    # Test 1: Create plan
    plan = planner.create_plan("Write a configuration file")
    assert plan is not None
    assert len(plan.tasks) > 0
    print(f"[OK] Created plan with {len(plan.tasks)} tasks")
    
    # Test 2: Execute planning phase
    planner.execute_step()
    assert planner.state == PlanState.EXECUTING
    print("[OK] Planning phase complete")
    
    # Test 3: Get current task
    task = planner.get_current_task()
    assert task is not None
    print(f"[OK] Current task: {task.description}")
    
    # Test 4: Mark task complete
    planner.mark_task_complete(task.id, {"result": "test"})
    assert task.status == "completed"
    print("[OK] Task marked complete")
    
    # Test 5: Complete all tasks
    while planner.state != PlanState.IDLE:
        planner.execute_step()
        current = planner.get_current_task()
        if current:
            planner.mark_task_complete(current.id, {"result": "test"})
    
    assert planner.state == PlanState.IDLE
    print("[OK] Plan completed, state returned to IDLE")
    
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_planner()
