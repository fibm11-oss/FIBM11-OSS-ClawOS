"""
ClawOS Autonomous Loop v2.0
============================

主执行循环 —— 把 Identity、Memory、Decision、Tool、Resource 五层串起来。

Author: Claw (Self-Designed)
Version: 2.0.0
"""

import time
import json
import logging
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

from .identity.self_identity import SelfIdentity
from .identity.personality import PersonalityManager
from .identity.values import ValueSystem
from .decision.planner import TaskPlanner, PlanState
from .decision.executor import ActionExecutor
from .decision.reflector import Reflector
from .decision.metacognition import MetacognitionMonitor, DecisionRecord
from .memory.manager import MemoryManager
from .tools.registry import ToolRegistry
from .resource.monitor import ResourceMonitor, VRAMCircuitBreaker

logger = logging.getLogger("claw.autonomous")


class AutonomousClaw:
    """
    ClawOS 自主循环 v2.0。

    五层架构的统一协调器：
    - Identity: 我是谁
    - Decision: 怎么做决定
    - Memory: 怎么记住
    - Tool: 能做什么
    - Resource: 能用多少
    """

    def __init__(self, config_path: str = "./config/claw.yaml"):
        self.config_path = Path(config_path)

        # ── 初始化各层 ──

        # Identity 层
        logger.info("[ClawOS] 初始化 Identity 层...")
        self.identity = SelfIdentity()
        self.personality = PersonalityManager()
        self.values = ValueSystem()

        # 注入依赖
        self.identity.personality = self.personality
        self.identity.values = self.values

        # Memory 层
        logger.info("[ClawOS] 初始化 Memory 层...")
        self.memory = MemoryManager()

        # Decision 层
        logger.info("[ClawOS] 初始化 Decision 层...")
        self.planner = TaskPlanner()
        self.executor = ActionExecutor()
        self.reflector = Reflector(
            identity=self.identity, memory=self.memory
        )
        self.metacognition = MetacognitionMonitor()

        # Tool 层
        logger.info("[ClawOS] 初始化 Tool 层...")
        self.tools = ToolRegistry()

        # Resource 层
        logger.info("[ClawOS] 初始化 Resource 层...")
        self.resource_monitor = ResourceMonitor()
        self.vram_breaker = VRAMCircuitBreaker()

        # 注入 Tool 层到 Executor
        self.executor.tools = self.tools

        # 任务队列
        self._task_queue: List[Dict] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None

        # 状态持久化
        self._state_file = Path("./memory/state.json")
        self._load_state()

        # 记录会话
        self.identity.increment_session()

        logger.info("=" * 50)
        logger.info(f"ClawOS v{self.identity.VERSION} 已初始化")
        logger.info(f"Session #{self.identity.get('session_count')}")
        logger.info("=" * 50)

    # ── 状态持久化 ──

    def _load_state(self):
        if self._state_file.exists():
            try:
                with open(self._state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    self._task_queue = state.get("task_queue", [])
                    logger.info(f"[ClawOS] 恢复 {len(self._task_queue)} 个待执行任务")
            except Exception as e:
                logger.error(f"[ClawOS] 状态加载失败: {e}")

    def _save_state(self):
        try:
            state = {
                "task_queue": self._task_queue,
                "last_updated": time.time(),
                "timestamp": datetime.now().isoformat(),
                "personality": self.personality.to_dict(),
                "memory_status": self.memory.status(),
            }
            self._state_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"[ClawOS] 状态保存失败: {e}")

    # ── 任务管理 ──

    def queue_task(self, goal: str, priority: int = 1):
        task = {
            "id": f"task_{int(time.time())}_{len(self._task_queue)}",
            "goal": goal,
            "priority": priority,
            "created_at": time.time(),
            "status": "queued",
        }
        self._task_queue.append(task)
        self._save_state()
        logger.info(f"[ClawOS] 任务入队: {goal}")

    # ── 主循环 ──

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._main_loop, daemon=True)
        self._thread.start()
        logger.info("[ClawOS] 自主循环已启动")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        self._save_state()
        logger.info("[ClawOS] 自主循环已停止")

    def _main_loop(self):
        """主执行循环"""
        while self._running:
            try:
                if self._task_queue:
                    task = self._task_queue.pop(0)
                    self._execute_task(task)
                    self._save_state()
                else:
                    self._idle_mode()

                time.sleep(5)

            except Exception as e:
                logger.error(f"[ClawOS] 循环异常: {e}")
                time.sleep(10)

    def _execute_task(self, task: Dict):
        """执行单个任务（完整决策循环）"""
        goal = task["goal"]
        logger.info(f"[ClawOS] 开始执行: {goal}")
        task["status"] = "executing"

        # ── PERCEIVE ──
        context = self.memory.get_context_summary()

        # ── THINK ──
        plan = self.planner.create_plan(goal, {"context": context})

        # ── ACT ──
        results = []
        for wave_ids in plan.waves:
            wave_tasks = [plan.tasks[tid] for tid in wave_ids
                         if tid in plan.tasks]
            wave_results = self.executor.execute_wave(wave_tasks)

            for result in wave_results:
                results.append(result)
                if result.success:
                    self.planner.mark_task_complete(result.task_id, result.result)
                else:
                    self.planner.mark_task_failed(result.task_id, result.error)

            # 检查显存熔断
            if not self.vram_breaker.check():
                logger.critical("[ClawOS] 显存熔断，停止执行")
                break

        # ── REFLECT ──
        reflection = self.reflector.reflect(plan, results)

        # 记录到元认知
        self.metacognition.log_decision(DecisionRecord(
            timestamp=time.time(),
            plan_id=plan.id,
            goal=goal,
            accuracy=reflection.accuracy,
            efficiency=reflection.efficiency,
            plan_adherence=1.0,  # 简化
        ))

        # 更新统计
        success = self.planner.is_plan_complete()
        task["status"] = "completed" if success else "failed"
        self.identity.increment_tasks(1 if success else 0)

        # 记录到记忆
        self.memory.remember({
            "content": f"任务: {goal} → {'完成' if success else '失败'} "
                       f"(准确率 {reflection.accuracy:.0%})",
            "type": "task_completion" if success else "task_failure",
            "importance": 0.7 if success else 0.5,
            "tags": ["task", goal[:20]],
        })

        logger.info(f"[ClawOS] 任务结束: {goal} [{task['status']}]")

    def _idle_mode(self):
        """空闲模式 —— 自主维护"""
        # 元认知检查
        report = self.metacognition.evaluate_self()
        if report.warning_signals:
            logger.warning(f"[ClawOS] 元认知警告: {report.warning_signals}")

        # 资源检查
        if not self.resource_monitor.is_healthy():
            logger.warning(f"[ClawOS] 资源异常: {self.resource_monitor.status()}")

    # ── 状态查询 ──

    def get_status(self) -> Dict[str, Any]:
        """获取完整状态"""
        return {
            "identity": self.identity.get_summary(),
            "personality": self.personality.to_dict(),
            "memory": self.memory.status(),
            "tools": self.tools.list_available(),
            "resources": self.resource_monitor.status(),
            "vram": self.vram_breaker.status(),
            "metacognition": self.metacognition.get_status(),
            "queued_tasks": len(self._task_queue),
            "planner_state": (
                self.planner.current_plan.state.name
                if self.planner.current_plan else "IDLE"
            ),
        }


# Singleton
_claw_instance: Optional[AutonomousClaw] = None


def get_claw() -> AutonomousClaw:
    global _claw_instance
    if _claw_instance is None:
        _claw_instance = AutonomousClaw()
    return _claw_instance
