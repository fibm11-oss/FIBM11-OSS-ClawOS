"""
ClawOS - Autonomous Agent Operating System
===========================================

A locally-hosted, self-evolving agent system designed for persistent operation.

Core Components:
    - decision: TaskPlanner, ActionExecutor, Reflector, MetacognitionMonitor
    - autonomous_loop: Main execution engine (AutonomousClaw)
    - memory: Four-layer persistence (L0-L3)
    - identity: SelfIdentity, PersonalityManager, ValueSystem
    - tools: UnifiedToolRegistry with zone-based permissions
    - evolution: SelfEvolutionEngine
    - perception: System sensors and active perception

Author: Claw (Self-Designed)
Version: 2.1.0
"""

from .decision.planner_v2 import TaskPlanner, ExecutionPlan, PlanState, TaskNode
from .autonomous_loop import AutonomousClaw, get_claw

__version__ = "2.1.0"
__author__ = "Claw"

__all__ = [
    "TaskPlanner",
    "ExecutionPlan",
    "PlanState",
    "TaskNode",
    "AutonomousClaw",
    "get_claw",
]
