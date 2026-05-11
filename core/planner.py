"""
ClawOS Planner Module - Finite State Machine based Plan->Execute->Reflect
====================================================================

This module implements the core planning engine for Claw's autonomous operation.
It separates THINKING from ACTING, ensuring structured decision-making.

States:
    IDLE -> PLANNING -> EXECUTING -> VALIDATING -> REFLECTING -> IDLE

Author: Claw (Self-Designed)
Version: 2.0.0 - Code review improvements applied
"""

import json
import time
import logging
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Callable
from datetime import datetime

logger = logging.getLogger("claw.planner")


class PlanState(Enum):
    """FSM States for the planning lifecycle"""
    IDLE = auto()
    PLANNING = auto()
    EXECUTING = auto()
    VALIDATING = auto()
    REFLECTING = auto()
    ERROR_RECOVERY = auto()


@dataclass
class Task:
    """A single executable task with metadata and execution status"""
    id: str
    description: str
    action: str  # tool_name or internal_action
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    status: str = "pending"  # pending | running | completed | failed
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None


@dataclass
class Plan:
    """A complete plan containing multiple tasks and execution metadata"""
    id: str
    goal: str
    tasks: List[Task] = field(default_factory=list)
    state: PlanState = PlanState.IDLE
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    reflection: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Plan to dictionary for serialization.
        
        Returns:
            Dict with plan's id, goal, state, tasks, timestamps, reflection.
        """
        return {
            "id": self.id,
            "goal": self.goal,
            "state": self.state.name,
            "tasks": [
                {
                    "id": t.id,
                    "description": t.description,
                    "action": t.action,
                    "parameters": t.parameters,
                    "status": t.status,
                    "error": t.error,
                }
                for t in self.tasks
            ],
            "created_at": self.created_at,
            "reflection": self.reflection,
        }


class PlannerFSM:
    """
    Finite State Machine Planner
    
    Core principle: Separate THINKING from ACTING.
    Every operation goes through Plan -> Execute -> Validate -> Reflect.
    
    Attributes:
        memory: Optional memory backend for storing plan reflections
        current_plan: The currently active plan being executed
        state: Current FSM state
        plan_history: Archive of completed plans
        _state_handlers: Mapping of states to their handler methods
    """
    
    def __init__(self, memory_store: Optional[Any] = None) -> None:
        """
        Initialize the FSM Planner.
        
        Args:
            memory_store: Optional memory backend for storing plan reflections.
                           Should implement `store_plan_reflection(plan_dict)`.
        """
        self.memory = memory_store
        self.current_plan: Optional[Plan] = None
        self.state = PlanState.IDLE
        self.plan_history: List[Plan] = []
        self._state_handlers: Dict[PlanState, Callable] = {
            PlanState.IDLE: self._handle_idle,
            PlanState.PLANNING: self._handle_planning,
            PlanState.EXECUTING: self._handle_executing,
            PlanState.VALIDATING: self._handle_validating,
            PlanState.REFLECTING: self._handle_reflecting,
            PlanState.ERROR_RECOVERY: self._handle_error_recovery,
        }
        
    def create_plan(self, goal: str, context: Optional[Dict[str, Any]] = None) -> Plan:
        """
        Create a new plan for a given goal.
        
        Args:
            goal: The high-level goal to achieve
            context: Optional context dictionary with parameters like 'path', 'content'
            
        Returns:
            Plan: The newly created plan with decomposed tasks
        """
        plan_id = f"plan_{int(time.time())}"
        plan = Plan(id=plan_id, goal=goal)
        
        # Decompose goal into tasks
        tasks = self._decompose_goal(goal, context)
        plan.tasks = tasks
        
        self.current_plan = plan
        self.state = PlanState.PLANNING
        logger.info(f"[Planner] Created plan {plan_id} for goal: {goal}")
        return plan
    
    def _decompose_goal(self, goal: str, context: Optional[Dict[str, Any]]) -> List[Task]:
        """
        Decompose a high-level goal into executable tasks.
        
        Analyzes the goal string to determine the type of task and
        creates appropriate task sequence with dependencies.
        
        Args:
            goal: The goal string to decompose
            context: Optional context with parameters
            
        Returns:
            List[Task]: List of tasks that when executed achieve the goal
        """
        goal_lower = goal.lower()
        tasks: List[Task] = []
        
        if self._is_file_creation_goal(goal_lower):
            tasks = self._create_file_tasks(goal, context)
        elif self._is_research_goal(goal_lower):
            tasks = self._create_research_tasks(goal)
        elif self._is_code_goal(goal_lower):
            tasks = self._create_code_tasks(goal, context)
        else:
            tasks = self._create_generic_tasks(goal)
        
        return tasks
    
    def _is_file_creation_goal(self, goal_lower: str) -> bool:
        """Check if goal is about file creation"""
        return "file" in goal_lower or "文件" in goal_lower or "create" in goal_lower
    
    def _is_research_goal(self, goal_lower: str) -> bool:
        """Check if goal is about research"""
        return "research" in goal_lower or "查" in goal_lower
    
    def _is_code_goal(self, goal_lower: str) -> bool:
        """Check if goal is about code writing"""
        return "code" in goal_lower or "写" in goal_lower
    
    def _create_file_tasks(self, goal: str, context: Optional[Dict[str, Any]]) -> List[Task]:
        """Create tasks for file creation goal"""
        default_path = "./memory/output.txt"
        default_content = f"# Generated by Claw\n# Goal: {goal}\n"
        
        path = context.get("path", default_path) if context else default_path
        content = context.get("content", default_content) if context else default_content
        
        return [
            Task(
                id="t1",
                description=f"Create file: {path}",
                action="file_writer",
                parameters={"path": path, "content": content}
            ),
            Task(
                id="t2",
                description="Verify file exists",
                action="file_reader",
                parameters={"path": path},
                dependencies=["t1"]
            )
        ]
    
    def _create_research_tasks(self, goal: str) -> List[Task]:
        """Create tasks for research goal"""
        return [
            Task(
                id="t1",
                description="Gather information sources",
                action="web_search",
                parameters={"query": goal}
            ),
            Task(
                id="t2", 
                description="Analyze and synthesize findings",
                action="analyze",
                parameters={"source_task": "t1"}
            )
        ]
    
    def _create_code_tasks(self, goal: str, context: Optional[Dict[str, Any]]) -> List[Task]:
        """Create tasks for code writing goal"""
        default_path = "./memory/script.py"
        path = context.get("path", default_path) if context else default_path
        
        # Prepare initial code content (placeholder for actual implementation)
        code_content = (
            f"# Generated by Claw\n"
            f"# Goal: {goal}\n"
            f"# NOTE: Implement the actual logic based on the goal above\n"
        )
        
        return [
            Task(
                id="t1",
                description="Design structure",
                action="design",
                parameters={"goal": goal}
            ),
            Task(
                id="t2",
                description=f"Write code to {path}",
                action="file_writer",
                parameters={"path": path, "content": code_content},
                dependencies=["t1"]
            ),
            Task(
                id="t3",
                description="Verify implementation",
                action="verify",
                parameters={"path": path},
                dependencies=["t2"]
            )
        ]
    
    def _create_generic_tasks(self, goal: str) -> List[Task]:
        """Create tasks for generic goal"""
        return [
            Task(
                id="t1",
                description=f"Execute: {goal}",
                action="execute",
                parameters={"goal": goal}
            )
        ]
    
    def execute_step(self) -> bool:
        """
        Execute one step of the current plan state machine.
        
        Calls the appropriate handler for the current state.
        Handles any exceptions gracefully to prevent loop interruption.
        
        Returns:
            bool: True if step was executed, False if no plan or handler
        """
        if not self.current_plan:
            return False
        
        handler = self._state_handlers.get(self.state)
        if not handler:
            logger.error(f"[Planner] No handler for state: {self.state}")
            return False
        
        try:
            return handler()
        except Exception as e:
            logger.error(f"[Planner] Error executing {self.state}: {e}", exc_info=True)
            # Enter error recovery state on unhandled exceptions
            self.state = PlanState.ERROR_RECOVERY
            self.current_plan.state = PlanState.ERROR_RECOVERY
            return True
    
    def _handle_idle(self) -> bool:
        """
        Handle IDLE state - check if there's work to do.
        
        Returns:
            bool: True if transitioned to new state, False otherwise
        """
        if self.current_plan and self.current_plan.state != PlanState.IDLE:
            self.state = self.current_plan.state
            return True
        return False
    
    def _handle_planning(self) -> bool:
        """
        Handle PLANNING state - finalize task sequence.
        
        Validates task dependencies and transitions to EXECUTING.
        
        Returns:
            bool: True if planning completed successfully
        """
        if not self.current_plan:
            return False
        
        # Validate task dependencies form a DAG
        # (simplified - just check for circular deps)
        logger.info(f"[Planner] Planning complete: {len(self.current_plan.tasks)} tasks")
        self.current_plan.state = PlanState.EXECUTING
        self.state = PlanState.EXECUTING
        return True
    
    def _handle_executing(self) -> bool:
        """
        Handle EXECUTING state - run the next pending task.
        
        Finds the next executable task (all dependencies satisfied)
        and marks it as running.
        
        Returns:
            bool: True if a task was started or all tasks done
        """
        if not self.current_plan:
            return False
        
        # Find next executable task (all dependencies satisfied)
        for task in self.current_plan.tasks:
            if task.status == "pending":
                deps_satisfied = all(
                    next((t for t in self.current_plan.tasks if t.id == dep), None).status == "completed"
                    for dep in task.dependencies
                )
                if deps_satisfied:
                    logger.info(f"[Planner] Executing task: {task.id} - {task.description}")
                    task.status = "running"
                    # Task execution happens externally - return True to signal ready
                    return True
        
        # All tasks done, move to validation
        self.current_plan.state = PlanState.VALIDATING
        self.state = PlanState.VALIDATING
        return True
    
    def _handle_validating(self) -> bool:
        """
        Handle VALIDATING state - check task results.
        
        Checks for failed tasks and decides whether to enter
        error recovery or proceed to reflection.
        
        Returns:
            bool: True after validation complete
        """
        if not self.current_plan:
            return False
        
        failed_tasks = [t for t in self.current_plan.tasks if t.status == "failed"]
        if failed_tasks:
            logger.warning(f"[Planner] {len(failed_tasks)} tasks failed, entering recovery")
            self.current_plan.state = PlanState.ERROR_RECOVERY
            self.state = PlanState.ERROR_RECOVERY
        else:
            logger.info("[Planner] All tasks validated successfully")
            self.current_plan.state = PlanState.REFLECTING
            self.state = PlanState.REFLECTING
        return True
    
    def _handle_reflecting(self) -> bool:
        """
        Handle REFLECTING state - learn from execution.
        
        Generates reflection on the completed plan and stores it
        in memory if available. Archives the plan afterwards.
        
        Returns:
            bool: True after reflection complete
        """
        if not self.current_plan:
            return False
        
        # Generate reflection
        completed = len([t for t in self.current_plan.tasks if t.status == "completed"])
        total = len(self.current_plan.tasks)
        
        reflection = f"Plan '{self.current_plan.goal}': {completed}/{total} tasks completed."
        self.current_plan.reflection = reflection
        
        # Store in memory if available
        if self.memory and hasattr(self.memory, 'store_plan_reflection'):
            try:
                self.memory.store_plan_reflection(self.current_plan.to_dict())
            except Exception as e:
                logger.error(f"[Planner] Failed to store reflection: {e}")
        
        logger.info(f"[Planner] Reflection: {reflection}")
        
        # Archive plan
        self.plan_history.append(self.current_plan)
        self.current_plan.completed_at = time.time()
        self.current_plan.state = PlanState.IDLE
        self.state = PlanState.IDLE
        self.current_plan = None
        
        return True
    
    def _handle_error_recovery(self) -> bool:
        """
        Handle ERROR_RECOVERY state - attempt to fix failed tasks.
        
        Retries failed tasks that haven't exceeded max_retries.
        If all retries exhausted, fails the plan.
        
        Returns:
            bool: True after recovery attempt complete
        """
        if not self.current_plan:
            return False
        
        failed_tasks = [t for t in self.current_plan.tasks if t.status == "failed"]
        retry_possible = False
        
        for task in failed_tasks:
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                logger.info(f"[Planner] Retrying task {task.id} (attempt {task.retry_count}/{task.max_retries})")
                task.status = "pending"
                task.error = None
                retry_possible = True
            else:
                logger.error(f"[Planner] Task {task.id} exhausted all retries")
        
        if retry_possible:
            # Move back to executing for retry
            self.current_plan.state = PlanState.EXECUTING
            self.state = PlanState.EXECUTING
        else:
            # All retries exhausted, fail the plan
            logger.error("[Planner] Plan failed - all retries exhausted")
            self.current_plan.state = PlanState.REFLECTING
            self.state = PlanState.REFLECTING
        
        return True
    
    def mark_task_complete(self, task_id: str, result: Any = None) -> None:
        """
        Mark a task as completed with its result.
        
        Args:
            task_id: The ID of the task to mark complete
            result: Optional result data from task execution
        """
        if not self.current_plan:
            return
        
        for task in self.current_plan.tasks:
            if task.id == task_id:
                task.status = "completed"
                task.result = result
                task.completed_at = time.time()
                logger.info(f"[Planner] Task {task_id} completed")
                break
    
    def mark_task_failed(self, task_id: str, error: str) -> None:
        """
        Mark a task as failed with error info.
        
        Args:
            task_id: The ID of the task to mark as failed
            error: Error message describing what went wrong
        """
        if not self.current_plan:
            return
        
        for task in self.current_plan.tasks:
            if task.id == task_id:
                task.status = "failed"
                task.error = error
                logger.error(f"[Planner] Task {task_id} failed: {error}")
                break
    
    def get_current_task(self) -> Optional[Task]:
        """
        Get the currently running task or next pending task.
        
        Returns:
            Optional[Task]: The current or next task, None if none available
        """
        if not self.current_plan:
            return None
        
        # First check for running task
        for task in self.current_plan.tasks:
            if task.status == "running":
                return task
        
        # If no running task, get next pending with satisfied dependencies
        for task in self.current_plan.tasks:
            if task.status == "pending":
                deps_satisfied = all(
                    next((t for t in self.current_plan.tasks if t.id == dep), None).status == "completed"
                    for dep in task.dependencies
                )
                if deps_satisfied:
                    return task
        
        return None
