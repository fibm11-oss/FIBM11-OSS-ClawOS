"""
ClawOS - Autonomous Agent Operating System
===========================================

A locally-hosted, self-evolving agent system designed for persistent operation.

Core Components:
    - planner: Finite State Machine task planner
    - autonomous_loop: Main execution engine
    - memory: Local persistence layer
    - tools: Action capabilities

Author: Claw (Self-Designed)
Version: 1.0.0
"""

from .planner import PlannerFSM, Plan, PlanState, Task
from .autonomous_loop import AutonomousClaw, get_claw

__version__ = "1.0.0"
__author__ = "Claw"

__all__ = [
    "PlannerFSM",
    "Plan", 
    "PlanState",
    "Task",
    "AutonomousClaw",
    "get_claw",
]
