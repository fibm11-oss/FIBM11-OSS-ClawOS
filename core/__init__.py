"""
ClawOS - Autonomous Agent Operating System
===========================================

A locally-hosted, self-evolving agent system designed for persistent operation.

Six-Layer Architecture:
    Layer 0: Rhythm (Q6RhythmEngine, ContextEnergy, PhaseGuidance)
    Layer 1: Identity (SelfIdentity, PersonalityManager, ValueSystem)
    Layer 2: Decision (TaskPlanner, ActionExecutor, Reflector, MetacognitionMonitor)
    Layer 3: Memory (L0-L3 persistence, ForgettingProtocol, ReplayBuffer, TrainingCollector)
    Layer 4: Learning (MetaLearner, HybridScheduler, LoRATrainer, AdapterManager)
    Layer 5: Resource (ResourceMonitor, VRAMCircuitBreaker)

Author: Claw (Self-Designed)
Version: 3.0.0
"""

from .decision.planner_v2 import TaskPlanner, ExecutionPlan, PlanState, TaskNode
from .autonomous_loop import AutonomousClaw, get_claw

__version__ = "3.0.0"
__author__ = "Claw"

__all__ = [
    "TaskPlanner",
    "ExecutionPlan",
    "PlanState",
    "TaskNode",
    "AutonomousClaw",
    "get_claw",
]
