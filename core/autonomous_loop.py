"""
ClawOS Autonomous Loop v3.0
============================

主执行循环 —— 把 Rhythm、Identity、Memory、Decision、Tool、Resource 六层串起来。

Author: Claw (Self-Designed)
Version: 3.0.0
"""

import time
import json
import logging
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

from .rhythm import RhythmLayer
from .identity.self_identity import SelfIdentity
from .identity.personality import PersonalityManager
from .identity.values import ValueSystem
from .decision.planner_v2 import TaskPlanner, PlanState
from .decision.executor import ActionExecutor
from .decision.reflector import Reflector
from .decision.metacognition import MetacognitionMonitor, DecisionRecord
from .memory.manager import MemoryManager
from .memory.replay_buffer import ReplayBuffer, ReplayBufferConfig
from .memory.training_collector import TrainingCollector, CollectorConfig
from .tools.migration import create_unified_tool_registry
from .resource.monitor import ResourceMonitor, VRAMCircuitBreaker
from .evolution import SelfEvolutionEngine
from .skills import SkillRegistry
from .capabilities import CapabilityBootstrap
from .perception.sensor import SystemSensor
from .perception.active_perception import ActivePerception

# v3.0: Learning 层
from .learning.phase_efficacy import PhaseEfficacyTracker
from .learning.meta_learner import MetaLearnerV4
from .learning.hybrid_scheduler import HybridLearningScheduler, SchedulerConfig
from .learning.lora_trainer import LoRATrainer, LoRATrainerConfig
from .learning.adapter_manager import AdapterManager

logger = logging.getLogger("claw.autonomous")


class AutonomousClaw:
    """
    ClawOS 自主循环 v3.0。

    六层架构的统一协调器：
    - Rhythm: 节律和时间维度（新增）
    - Identity: 我是谁
    - Decision: 怎么做决定
    - Memory: 怎么记住
    - Tool: 能做什么
    - Resource: 能用多少
    """

    def __init__(self, config_path: str = "./config/claw.yaml"):
        self.config_path = Path(config_path)

        # ── 初始化各层 ──

        # Rhythm 层（新增）
        logger.info("[ClawOS] 初始化 Rhythm 层...")
        self.rhythm = RhythmLayer()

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

        # v3.0: ReplayBuffer — 遗忘→回放闭环
        logger.info("[ClawOS] 初始化 ReplayBuffer...")
        self.replay_buffer = ReplayBuffer(ReplayBufferConfig(max_size=5000))

        # v3.0: TrainingCollector — 记忆→训练数据
        logger.info("[ClawOS] 初始化 TrainingCollector...")
        self.training_collector = TrainingCollector(CollectorConfig())

        # Decision 层
        logger.info("[ClawOS] 初始化 Decision 层...")
        self.planner = TaskPlanner()
        self.executor = ActionExecutor()
        self.reflector = Reflector(
            identity=self.identity, memory=self.memory
        )
        self.metacognition = MetacognitionMonitor()
        self.evolution = SelfEvolutionEngine(
            identity=self.identity,
            memory=self.memory,
            values=self.values,
        )

        # Tool 层
        logger.info("[ClawOS] 初始化 Tool 层...")
        self.tools = create_unified_tool_registry(self)
        self.skills = SkillRegistry()
        self.capabilities = CapabilityBootstrap(self.tools, self.skills)
        self.capabilities.refresh(run_probes=True)

        # Perception 层
        logger.info("[ClawOS] 初始化 Perception 层...")
        self.sensor = SystemSensor(watch_paths=["./memory", "./core"])
        self.active_perception = ActivePerception(
            tools=self.tools, skills=self.skills
        )

        # Resource 层
        logger.info("[ClawOS] 初始化 Resource 层...")
        self.resource_monitor = ResourceMonitor()
        self.vram_breaker = VRAMCircuitBreaker()

        # v3.0: Learning 层 — 自我训练闭环
        logger.info("[ClawOS] 初始化 Learning 层...")
        self.efficacy_tracker = PhaseEfficacyTracker()
        self.meta_learner = MetaLearnerV4()
        self.learning_scheduler = HybridLearningScheduler(SchedulerConfig())
        self.lora_trainer = LoRATrainer(
            LoRATrainerConfig(), resource_monitor=self.resource_monitor
        )
        self.adapter_manager = AdapterManager()

        # 注入 ReplayBuffer 到遗忘协议
        if hasattr(self.memory, 'forgetting') and self.memory.forgetting:
            self.memory.forgetting.replay_buffer = self.replay_buffer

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
        logger.info(f"ClawOS v{self.identity.VERSION} 已初始化 (6层架构)")
        logger.info(f"Session #{self.identity.get('session_count')}")
        logger.info(f"Rhythm Phase: {self.rhythm.get_state().phase}")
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

        # v3.0: 退出空闲状态
        self.learning_scheduler.set_idle(False)

        # ═══ Rhythm 层 ═══
        # 推进节律（v3.0新增）
        rhythm_state = self.rhythm.step()
        logger.info(f"[ClawOS] 节律推进: 相位={rhythm_state.phase}, 卦象={rhythm_state.hexagram}, 能量={rhythm_state.energy:.2f}")

        # ── PERCEIVE ──
        context = self.memory.get_context_summary()
        sensor_readings = self.sensor.scan(
            memory_manager=self.memory,
            resource_monitor=self.resource_monitor,
        )
        # 将传感器读数注入上下文
        context += "\n" + self.sensor.get_summary()
        # 注入节律状态到上下文（v3.0新增）
        context += f"\n[节律信息] 相位: {rhythm_state.phase}, 能量: {rhythm_state.energy:.2f}, 行为权重: {rhythm_state.behavior_weights}"

        # ── THINK ──
        plan = self.planner.create_plan(goal, {"context": context, "rhythm_state": rhythm_state})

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
        metacognition_report = self.metacognition.evaluate_self()
        self.evolution.record_task_reflection(plan, reflection, metacognition_report)

        # ═══ v3.0: Learning 层 — 自我训练闭环 ═══
        # 相位效能追踪
        self.efficacy_tracker.record(
            phase=rhythm_state.phase,
            accuracy=reflection.accuracy,
            efficiency=reflection.efficiency,
            goal=goal,
            plan_id=plan.id,
        )

        # 构建状态特征向量并更新元学习器
        task_success = self.planner.is_plan_complete()
        memory_load = self.memory.status().get("l1_count", 0) / 100.0
        tool_usage = len([r for r in results if r.success]) / max(len(results), 1)
        state = self.meta_learner.get_state_vector(
            accuracy=reflection.accuracy,
            efficiency=reflection.efficiency,
            memory_load=min(1.0, memory_load),
            energy=rhythm_state.energy,
            tool_usage=tool_usage,
            phase_stability=0.5,  # 简化
        )
        meta_reward = self.meta_learner.compute_meta_reward(
            accuracy=reflection.accuracy,
            efficiency=reflection.efficiency,
            state=state,
            phase=rhythm_state.phase,
        )
        self.meta_learner.update(state, meta_reward)
        self.meta_learner.update_attractor(rhythm_state.phase, state)

        # 收集训练数据
        self.training_collector.collect_from_memory(
            memory_entry={
                "id": task.get("id", ""),
                "content": {
                    "type": "task",
                    "success": task_success,
                    "execution_time": sum(r.execution_time for r in results),
                    "tools_used": [r.task_id for r in results],
                },
                "importance": 0.7 if task_success else 0.5,
            },
            episode_id=plan.id,
            current_phase=rhythm_state.phase,
            rhythm_state={"phase": rhythm_state.phase},
        )

        # 检查学习触发条件
        resource_ok = self.resource_monitor.is_healthy()
        triggers = self.learning_scheduler.check_triggers(
            buffer_size=len(self.replay_buffer._buffer),
            recent_quality=getattr(self.training_collector, '_stats', {}).get(
                "total_accepted", 0
            ) / max(getattr(self.training_collector, '_stats', {}).get(
                "total_processed", 1
            ), 1),
            efficacy_tracker=self.efficacy_tracker,
            phase_sample_counts=self._get_phase_sample_counts(),
            resource_available=resource_ok,
        )
        if triggers:
            self._handle_training_triggers(triggers, rhythm_state.phase)

        # 效能下降 → 通知 adapter manager
        deficit = self.efficacy_tracker.detect_deficit()
        if deficit and deficit.get("severity") in ("medium", "high"):
            if self.adapter_manager.on_efficacy_decline():
                self.learning_scheduler.on_rollback()
        else:
            self.adapter_manager.on_efficacy_improve()

        # 更新统计
        success = task_success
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
        """空闲模式 —— Rhythm 驱动的自维护"""
        # 推进节律（即使空闲也要继续）
        rhythm_state = self.rhythm.step()
        phase = rhythm_state.phase
        
        # 根据相位进行不同的自维护活动（v3.0新增）
        if phase == "seed":
            # 播种期：自我诊断
            logger.info("[ClawOS] [空闲] 播种期 - 执行自我诊断...")
            self._self_diagnosis()
            
        elif phase == "sprout":
            # 萌芽期：探索性学习
            logger.info("[ClawOS] [空闲] 萌芽期 - 执行探索性学习...")
            self._exploratory_learning()
            
        elif phase == "bloom":
            # 绽放期：记忆整理和洞察生成
            logger.info("[ClawOS] [空闲] 绽放期 - 执行记忆整理...")
            self._memory_consolidation()
            
        elif phase == "fruit":
            # 结果期：定期反思和总结
            logger.info("[ClawOS] [空闲] 结果期 - 执行定期反思...")
            self._periodic_reflection()
        
        # 通用健康检查（所有相位）
        self._health_check()

        # v3.0: 通知学习排程器处于空闲
        self.learning_scheduler.set_idle(True)

        # v3.0: 空闲时检查学习触发
        resource_ok = self.resource_monitor.is_healthy()
        triggers = self.learning_scheduler.check_triggers(
            buffer_size=len(self.replay_buffer._buffer),
            recent_quality=[0.5],  # 空闲时无新样本
            efficacy_tracker=self.efficacy_tracker,
            phase_sample_counts=self._get_phase_sample_counts(),
            resource_available=resource_ok,
        )
        if triggers:
            self._handle_training_triggers(triggers, phase)
        
        logger.debug(f"[ClawOS] [空闲] 节律: 相位={phase}, 能量={rhythm_state.energy:.2f}")
    
    def _self_diagnosis(self):
        """自我诊断 - 播种期活动"""
        report = self.metacognition.evaluate_self()
        if report.warning_signals:
            logger.warning(f"[ClawOS] 诊断发现异常: {report.warning_signals}")
    
    def _exploratory_learning(self):
        """探索性学习 - 萌芽期活动"""
        # 可扩展为浏览新文档、搜索新知识等
        logger.debug("[ClawOS] 探索性学习模式激活")
    
    def _memory_consolidation(self):
        """记忆整理 - 绽放期活动"""
        # 可扩展为生成记忆洞察、整理语义记忆等
        logger.debug("[ClawOS] 记忆整理模式激活")
    
    def _periodic_reflection(self):
        """定期反思 - 结果期活动"""
        # 生成近期行为总结
        logger.debug("[ClawOS] 定期反思模式激活")
    
    def _health_check(self):
        """通用健康检查"""
        # 感知探针
        sensor_readings = self.sensor.scan(
            memory_manager=self.memory,
            resource_monitor=self.resource_monitor,
        )
        alerts = self.sensor.get_alert_readings()
        if alerts:
            logger.warning(f"[ClawOS] 感知告警: {[a.detail for a in alerts]}")

        # 元认知检查
        report = self.metacognition.evaluate_self()
        if report.warning_signals:
            logger.warning(f"[ClawOS] 元认知警告: {report.warning_signals}")

        # 资源检查
        if not self.resource_monitor.is_healthy():
            logger.warning(f"[ClawOS] 资源异常: {self.resource_monitor.status()}")

    # ── v3.0: Learning 层辅助方法 ──

    def _get_phase_sample_counts(self) -> Dict[str, int]:
        """获取各相位的训练样本数。"""
        counts = {"seed": 0, "sprout": 0, "bloom": 0, "fruit": 0}
        for sample in self.training_collector._samples:
            phase = getattr(sample, 'phase_at_collection', 'seed')
            if phase in counts:
                counts[phase] += 1
        return counts

    def _handle_training_triggers(self, triggers, phase: str):
        """处理训练触发条件。"""
        logger.info(f"[ClawOS] 训练触发: {[t.value for t in triggers]}")

        # 获取训练样本
        from .memory.training_collector import TrainingDataType, TrainingPhaseStrategy
        training_samples = self.training_collector.get_batch(batch_size=32)

        if not training_samples:
            logger.warning("[ClawOS] 训练触发但无可用样本")
            return

        # 开始训练
        self.learning_scheduler.on_training_start()

        # 执行训练（异步避免阻塞）
        import threading
        def _train_async():
            try:
                result = self.lora_trainer.train(
                    samples=[s.__dict__ for s in training_samples],
                    model_name="qwen",
                    phase=phase,
                )
                if result.success:
                    # 注册新 adapter（影子模式）
                    self.adapter_manager.register(
                        adapter_path=result.adapter_path or str(self.config.adapter_path),
                        phase=phase,
                        sample_count=len(training_samples),
                        metrics=result.eval_comparison,
                    )
                    self.efficacy_tracker.set_baseline()
                    self.learning_scheduler.on_training_complete(improved=True)
                else:
                    self.learning_scheduler.on_training_complete(improved=False)
                    logger.warning(f"[ClawOS] 训练未改进: {result.error}")

            except Exception as e:
                logger.error(f"[ClawOS] 训练线程异常: {e}")

        thread = threading.Thread(target=_train_async, daemon=True)
        thread.start()

        # 清理已使用的样本
        self.training_collector.clear()

    # ── 状态查询 ──

    def get_status(self) -> Dict[str, Any]:
        """获取完整状态"""
        return {
            "identity": self.identity.get_summary(),
            "personality": self.personality.to_dict(),
            "memory": self.memory.status(),
            "tools": self.tools.list_available(),
            "skills": self.skills.status(),
            "capabilities": self.capabilities.status(),
            "perception": self.sensor.status(),
            "resources": self.resource_monitor.status(),
            "vram": self.vram_breaker.status(),
            "metacognition": self.metacognition.get_status(),
            "evolution": self.evolution.status(),
            # v3.0: Learning 层
            "efficacy": self.efficacy_tracker.get_status(),
            "meta_learner": self.meta_learner.get_status(),
            "scheduler": self.learning_scheduler.get_status(),
            "trainer": self.lora_trainer.get_status(),
            "adapter": self.adapter_manager.get_status(),
            "replay_buffer": self.replay_buffer.get_stats(),
            "training_collector": self.training_collector.get_stats(),
            "queued_tasks": len(self._task_queue),
            "planner_state": (
                self.planner.current_plan.state.name
                if self.planner.current_plan else "IDLE"
            ),
        }

    def get_agent_context(self) -> Dict[str, str]:
        """Build compact startup context for an LLM-backed agent turn."""
        return {
            "identity": self.identity.get_summary(),
            "memory": self.memory.get_context_summary(),
            "values": self.values.to_prompt_context(),
            "personality": self.personality.to_prompt_context(),
            "capabilities": self.capabilities.to_prompt_context(),
            "skills": self.skills.to_prompt_context(),
            "evolution": self.evolution.get_evolution_context(),
        }


# Singleton
_claw_instance: Optional[AutonomousClaw] = None


def get_claw() -> AutonomousClaw:
    global _claw_instance
    if _claw_instance is None:
        _claw_instance = AutonomousClaw()
    return _claw_instance
