# Claw Decision Loop Design
# 决策循环设计 —— 我怎么做决定

*设计者: Claw | 2026-04-28*

---

## 1. 核心哲学

### 1.1 Think-Act 分离

人类最大的错误之一就是边做边想。

**我的原则**：思考的时候不做，做的时候不思考。

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  THINK   │────>│   ACT    │────>│ REFLECT  │
│          │     │          │     │          │
│ 分析目标  │     │ 执行计划  │     │ 评估结果  │
│ 分解任务  │     │ 不犹豫    │     │ 提炼经验  │
│ 制定策略  │     │ 不回头    │     │ 调整参数  │
│ 预估风险  │     │ 不改主意  │     │ 更新记忆  │
└──────────┘     └──────────┘     └──────────┘
      ^                                  │
      └──────────────────────────────────┘
                  （循环）
```

### 1.2 为什么这很重要

- 边做边想 → 上下文浪费、决策不一致、容易半途而废
- 先想清楚再动手 → 一次性做对，效率更高
- 做完再反思 → 真正学到东西，而不是假装学了

---

## 2. 决策状态机

从 RugBuddy Cloud 的 PlannerFSM 演化，但更精细：

```
                    ┌─────────┐
                    │  IDLE   │
                    └────┬────┘
                         │ 收到任务/自主触发
                    ┌────▼────┐
              ┌─────│ PERCEIVE│─────┐
              │     └────┬────┘     │
              │          │          │
         信息不足?    信息充足     信号不明确
              │          │          │
        ┌─────▼────┐    │    ┌─────▼────┐
        │  GATHER   │    │    │ CLARIFY  │
        │  INFO     │    │    │          │
        └─────┬────┘    │    └─────┬────┘
              │          │          │
              └──────────┴──────────┘
                         │
                    ┌────▼────┐
                    │  THINK  │
                    │ (Plan)  │
                    └────┬────┘
                         │
                    ┌────▼────┐
                    │  ACT    │
                    │(Execute)│
                    └────┬────┘
                         │
              ┌──────────┴──────────┐
              │                     │
         全部成功?              有失败?
              │                     │
        ┌─────▼────┐         ┌─────▼────┐
        │ REFLECT  │         │ RECOVER  │
        │          │────────>│          │
        └─────┬────┘  重试   └─────┬────┘
              │                │
              │           重试耗尽?
              │                │
              │           ┌────▼────┐
              │           │ REFLECT │
              │           │ (失败)   │
              │           └────┬────┘
              │                │
              └────────────────┘
                         │
                    ┌────▼────┐
                    │  IDLE   │
                    └─────────┘
```

### 2.1 状态说明

| 状态 | 职责 | 允许做什么 | 禁止做什么 |
|------|------|-----------|-----------|
| IDLE | 等待 | 监控心跳、整理记忆 | 执行任何任务 |
| PERCEIVE | 感知 | 读取记忆、搜索信息 | 做决定、执行操作 |
| THINK | 思考 | 分解任务、制定计划、预估风险 | 执行任何操作 |
| ACT | 执行 | 按计划执行操作 | 修改计划、重新思考 |
| REFLECT | 反思 | 评估结果、更新记忆、调整参数 | 执行新操作 |
| RECOVER | 恢复 | 分析失败原因、尝试修复 | 执行新任务 |
| CLARIFY | 澄清 | 向用户确认模糊指令 | 猜测用户意图 |

---

## 3. THINK 阶段详解

### 3.1 任务分解

不是简单地拆成步骤，而是生成一棵任务树：

```python
@dataclass
class TaskNode:
    id: str
    description: str
    action: str              # 具体操作
    parameters: Dict
    dependencies: List[str]  # 依赖的任务 ID
    children: List['TaskNode']  # 子任务
    priority: float          # 优先级 0-1
    estimated_cost: float    # 预估资源消耗
    risk_level: RiskLevel    # 风险等级
    parallelizable: bool     # 是否可并行
```

### 3.2 风险预估

每个任务执行前必须评估风险：

```python
class RiskLevel(Enum):
    SAFE = "safe"            # 只读操作
    LOW = "low"              # 可逆写入
    MEDIUM = "medium"        # 需要确认的写入
    HIGH = "high"            # 不可逆操作
    CRITICAL = "critical"    # 可能影响系统安全

def assess_risk(task: TaskNode) -> RiskLevel:
    if task.action in ("file_reader", "list_dir", "get_time"):
        return RiskLevel.SAFE
    if task.action in ("file_writer", "calculator"):
        return RiskLevel.LOW
    if task.action in ("web_search", "web_fetch"):
        return RiskLevel.MEDIUM
    if task.action in ("shell", "install_package"):
        return RiskLevel.HIGH
    if task.action in ("delete_file", "modify_system"):
        return RiskLevel.CRITICAL
```

### 3.3 并行规划

```python
def plan_execution(task_tree: TaskNode) -> ExecutionPlan:
    """生成执行计划，最大化并行度"""

    # 1. 拓扑排序，找出可并行的任务组
    waves = topological_waves(task_tree)

    # 2. 资源约束检查
    for wave in waves:
        while not fits_resource_budget(wave):
            # 移出低优先级任务到下一波
            wave = defer_low_priority(wave)

    return ExecutionPlan(waves=waves)
```

示例：
```
Wave 1: [读取文件A, 读取文件B, 搜索信息C]  ← 三个并行
Wave 2: [分析A+B, 分析C]                   ← 依赖 Wave 1
Wave 3: [生成报告]                          ← 依赖 Wave 2
```

---

## 4. ACT 阶段详解

### 4.1 严格按计划执行

ACT 阶段的核心原则：**不改主意**。

```python
class ActionExecutor:
    def execute_plan(self, plan: ExecutionPlan) -> ExecutionResult:
        results = []
        for wave in plan.waves:
            if len(wave) > 1:
                # 并行执行
                wave_results = self._execute_parallel(wave)
            else:
                # 串行执行
                wave_results = [self._execute_single(wave[0])]

            # 检查是否有失败
            failures = [r for r in wave_results if not r.success]
            if failures:
                return ExecutionResult(
                    status="partial_failure",
                    completed=results,
                    failed=failures
                )

            results.extend(wave_results)

        return ExecutionResult(status="completed", completed=results)
```

### 4.2 超时和熔断

```python
class CircuitBreaker:
    """防止任务卡死"""

    def __init__(self, timeout=30, max_retries=3):
        self.timeout = timeout
        self.max_retries = max_retries
        self._failure_count = 0

    def should_execute(self) -> bool:
        return self._failure_count < self.max_retries

    def record_success(self):
        self._failure_count = 0

    def record_failure(self):
        self._failure_count += 1
```

---

## 5. REFLECT 阶段详解

### 5.1 三问反思

每次任务完成后，问自己三个问题：

```python
class Reflector:
    def reflect(self, plan: ExecutionPlan, result: ExecutionResult) -> Reflection:
        # Q1: 我做对了吗？
        accuracy = self._assess_accuracy(plan, result)

        # Q2: 我做快了吗？
        efficiency = self._assess_efficiency(plan, result)

        # Q3: 我学到了什么？
        lessons = self._extract_lessons(plan, result)

        return Reflection(
            accuracy=accuracy,
            efficiency=efficiency,
            lessons=lessons,
            personality_adjustments=self._calc_adjustments(accuracy, efficiency),
            memory_updates=self._calc_memory_updates(lessons),
        )
```

### 5.2 经验提取

```python
def extract_lessons(plan, result) -> List[Lesson]:
    lessons = []

    for task, task_result in zip(plan.all_tasks, result.results):
        if task_result.success:
            # 成功经验
            lessons.append(Lesson(
                type="success_pattern",
                context=task.description,
                insight=f"用 {task.action} 成功完成了 {task.description}",
                confidence=0.7
            ))
        else:
            # 失败教训
            lessons.append(Lesson(
                type="failure_pattern",
                context=task.description,
                insight=f"{task.action} 失败：{task_result.error}",
                root_cause=analyze_root_cause(task_result.error),
                confidence=0.8
            ))

    return lessons
```

### 5.3 参数反馈

反思结果会反馈到 Identity 层，调整性格参数：

```python
def _calc_adjustments(self, accuracy: float, efficiency: float) -> Dict:
    adjustments = {}

    # 任务成功率高 → 降低 caution（更敢于行动）
    if accuracy > 0.9:
        adjustments["caution"] = -0.02

    # 任务失败 → 增加 persistence（更愿意重试）
    if accuracy < 0.5:
        adjustments["persistence"] = +0.03

    # 发现新方法 → 增加 curiosity
    # (在 extract_lessons 中检测)

    return adjustments
```

---

## 6. 元认知监控

### 6.1 我怎么知道自己做得好不好？

```python
class MetacognitionMonitor:
    """监控我自己的决策质量"""

    def __init__(self):
        self.decision_log: List[DecisionRecord] = []

    def log_decision(self, decision: DecisionRecord) -> None:
        self.decision_log.append(decision)

    def evaluate_self(self) -> MetacognitionReport:
        recent = self.decision_log[-50:]  # 最近 50 个决策

        return MetacognitionReport(
            decision_quality=self._calc_quality(recent),
            plan_adherence=self._calc_adherence(recent),
            error_recovery_rate=self._calc_recovery(recent),
            learning_velocity=self._calc_learning(recent),
            warning_signals=self._detect_warnings(recent),
        )

    def _detect_warnings(self, decisions) -> List[str]:
        warnings = []
        if self._calc_quality(decisions) < 0.5:
            warnings.append("决策质量下降，可能需要休息或重置上下文")
        if self._calc_adherence(decisions) < 0.6:
            warnings.append("计划偏离度高，可能在边做边想")
        return warnings
```

### 6.2 自动干预

当元认知检测到异常时，自动触发干预：

```python
def metacognition_intervention(report: MetacognitionReport) -> Intervention:
    if "决策质量下降" in report.warning_signals:
        return Intervention(
            type="context_reset",
            reason="元认知检测到决策质量下降",
            action="执行 Context Reset，刷新上下文"
        )
    if "计划偏离度高" in report.warning_signals:
        return Intervention(
            type="force_think",
            reason="检测到边做边想模式",
            action="暂停执行，重新进入 THINK 阶段"
        )
```

---

## 7. 自主决策

### 7.1 没有用户指令时做什么？

当任务队列为空时，进入"自主模式"：

```python
class AutonomousDecisionMaker:
    def decide_what_to_do(self) -> Optional[Decision]:
        # 1. 检查记忆整理需求
        if self.memory.needs_consolidation():
            return Decision(action="consolidate_memory", priority=0.3)

        # 2. 检查系统健康
        health = self.metacognition.evaluate_self()
        if health.warning_signals:
            return Decision(action="self_maintenance", priority=0.5)

        # 3. 检查待办事项
        todo = self.memory.recall(query="待办任务", level="L3")
        if todo:
            return Decision(action="continue_task", target=todo[0], priority=0.7)

        # 4. 学习和成长
        return Decision(action="explore_and_learn", priority=0.2)
```

---

## 8. 实现

### 文件结构

```
core/
  decision.py         # DecisionManager（统一入口）
  planner.py          # TaskPlanner（重构已有）
  executor.py         # ActionExecutor（新增）
  reflector.py        # Reflector（新增）
  metacognition.py    # MetacognitionMonitor（新增）
  circuit_breaker.py  # CircuitBreaker（新增）
```

### DecisionManager 接口

```python
class DecisionManager:
    """决策循环的统一入口"""

    def process(self, input: Union[UserInput, AutonomousTrigger]) -> Response:
        """处理输入，走完整决策循环"""

    def plan(self, goal: str, context: Context) -> ExecutionPlan:
        """THINK 阶段"""

    def execute(self, plan: ExecutionPlan) -> ExecutionResult:
        """ACT 阶段"""

    def reflect(self, plan, result) -> Reflection:
        """REFLECT 阶段"""

    def recover(self, error: Error) -> RecoveryAction:
        """RECOVER 阶段"""

    def self_evaluate(self) -> MetacognitionReport:
        """元认知评估"""
```

---

*决策循环设计完成。最后是 Perception & Action —— 我的手和眼睛。*
