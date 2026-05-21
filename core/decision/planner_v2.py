"""
ClawOS Task Planner v3.0
==========================

升級版規劃器：支持真正的 DAG、優先度管理、與模板化任務分解。

v3.0 改進：
- 節律感知規劃（根據相位調整規劃策略）
- TaskDAG: 有向無環圖管理，支持複雜依賴
- PriorityScheduler: 智能優先度排程
- TaskTemplate: 模板化的任務分解
- 動態波次生成: 基於優先度而非線性依賴

Author: Claw
Version: 3.0.0
"""

import time
import logging
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Set, Tuple
from collections import defaultdict
import heapq

logger = logging.getLogger("claw.decision.planner_v2")


class PlanState(Enum):
    """規劃狀態"""
    IDLE = auto()
    PERCEIVE = auto()
    THINK = auto()
    ACT = auto()
    REFLECT = auto()
    RECOVER = auto()


@dataclass
class TaskNode:
    """任務節點"""
    id: str
    description: str
    action: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: Set[str] = field(default_factory=set)  # 改為集合，支持多依賴
    priority: float = 0.5  # 0-1，1 最高
    risk_level: str = "safe"  # safe, low, medium, high, critical
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    estimated_duration: float = 5.0  # 秒
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None

    def __lt__(self, other: 'TaskNode') -> bool:
        """用於優先度隊列排序（倒序）"""
        return self.priority > other.priority


@dataclass
class ExecutionPlan:
    """執行計劃"""
    id: str
    goal: str
    tasks: Dict[str, TaskNode] = field(default_factory=dict)
    state: PlanState = PlanState.IDLE
    waves: List[List[str]] = field(default_factory=list)  # 按優先度與依賴生成的波次
    created_at: float = field(default_factory=time.time)
    reflection: Optional[str] = None
    dag: Optional['TaskDAG'] = None


@dataclass
class TaskTemplate:
    """任務模板"""
    name: str
    description: str
    pattern: List[str]  # 目標中要匹配的關鍵詞
    subtasks: List[Dict[str, Any]] = field(default_factory=list)  # 預定義的子任務清單
    
    def matches(self, goal: str) -> bool:
        """檢查目標是否匹配該模板"""
        goal_lower = goal.lower()
        return any(p.lower() in goal_lower for p in self.pattern)


class TaskDAG:
    """
    任務有向無環圖 —— 管理複雜的任務依賴關係。
    """

    def __init__(self):
        self.tasks: Dict[str, TaskNode] = {}
        self.adjacency: Dict[str, Set[str]] = defaultdict(set)  # task_id -> dependent task IDs
        self.reverse_adjacency: Dict[str, Set[str]] = defaultdict(set)  # task_id -> dependencies

    def add_task(self, task: TaskNode) -> None:
        """添加任務到 DAG"""
        self.tasks[task.id] = task
        for dep in task.dependencies:
            self.adjacency[dep].add(task.id)
            self.reverse_adjacency[task.id].add(dep)

    def get_ready_tasks(self, completed: Set[str]) -> List[TaskNode]:
        """獲取當前準備好執行的任務（依賴已滿足）"""
        ready = []
        for task_id, task in self.tasks.items():
            if task.status == "pending" and task_id not in completed:
                if all(dep in completed for dep in task.dependencies):
                    ready.append(task)
        return ready

    def get_blocked_tasks(self) -> List[TaskNode]:
        """獲取被阻塞的任務（依賴未滿足）"""
        blocked = []
        for task_id, task in self.tasks.items():
            if task.status == "pending":
                if not all(self.tasks[dep].status == "completed" for dep in task.dependencies if dep in self.tasks):
                    blocked.append(task)
        return blocked

    def has_cycles(self) -> bool:
        """檢測是否存在環"""
        visited = set()
        rec_stack = set()
        
        def _dfs(node_id: str) -> bool:
            visited.add(node_id)
            rec_stack.add(node_id)
            for neighbor in self.adjacency.get(node_id, []):
                if neighbor not in visited:
                    if _dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            rec_stack.remove(node_id)
            return False
        
        for task_id in self.tasks:
            if task_id not in visited:
                if _dfs(task_id):
                    return True
        return False

    def topological_sort(self) -> List[str]:
        """拓撲排序 —— 返回無環排列順序"""
        if self.has_cycles():
            raise ValueError("DAG contains cycles")
        
        in_degree = {tid: len(task.dependencies) for tid, task in self.tasks.items()}
        queue = [tid for tid, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            node = queue.pop(0)
            result.append(node)
            for dependent in self.adjacency.get(node, []):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
        
        return result


class PriorityScheduler:
    """
    優先度排程器 —— 基於優先度與依賴關係生成執行波次。
    """

    def __init__(self):
        self.scheduled_tasks: List[TaskNode] = []

    def schedule(self, dag: TaskDAG) -> List[List[str]]:
        """
        基於優先度與依賴關係生成執行波次。
        
        策略：
        1. 優先度高的任務優先排列
        2. 尊重依賴約束
        3. 同一波次內的任務可並行執行
        """
        if dag.has_cycles():
            raise ValueError("DAG contains cycles, cannot schedule")
        
        waves = []
        completed = set()
        
        while len(completed) < len(dag.tasks):
            # 獲取準備好的任務
            ready = dag.get_ready_tasks(completed)
            
            if not ready:
                # 檢測死鎖（被阻塞的任務 + 沒有準備好的任務）
                blocked = dag.get_blocked_tasks()
                if blocked:
                    logger.error(f"[Scheduler] 檢測到死鎖: {[t.id for t in blocked]}")
                break
            
            # 按優先度排序
            ready.sort(key=lambda t: t.priority, reverse=True)
            
            # 貪心：挑選優先度高的任務，同時保留其他準備好的低優先度任務作為備選
            wave = [ready[0].id]
            completed.add(ready[0].id)
            
            # 添加其他準備好且優先度接近的任務（可並行）
            for i in range(1, len(ready)):
                task = ready[i]
                # 如果優先度差異不大（±0.2），可以並行
                if abs(task.priority - ready[0].priority) < 0.2:
                    wave.append(task.id)
                    completed.add(task.id)
            
            waves.append(wave)
        
        return waves


class TaskTemplateLibrary:
    """任務模板庫"""

    def __init__(self):
        self.templates: Dict[str, TaskTemplate] = {}
        self._init_default_templates()

    def _init_default_templates(self):
        """初始化預設模板"""
        
        # 文件操作模板
        self.register(TaskTemplate(
            name="file_operation",
            description="文件創建、讀取或修改",
            pattern=["文件", "file", "創建", "create", "write", "讀取", "read"],
            subtasks=[
                {"id": "t1", "description": "檢查目標路徑", "action": "path_check", "priority": 0.9},
                {"id": "t2", "description": "執行文件操作", "action": "file_operation", "priority": 0.8, "dependencies": ["t1"]},
                {"id": "t3", "description": "驗證結果", "action": "verify", "priority": 0.7, "dependencies": ["t2"]},
            ]
        ))
        
        # 研究/搜索模板
        self.register(TaskTemplate(
            name="research",
            description="信息搜索與分析",
            pattern=["搜索", "search", "研究", "research", "查找", "find", "分析", "analyze"],
            subtasks=[
                {"id": "t1", "description": "搜集信息", "action": "gather", "priority": 0.9},
                {"id": "t2", "description": "評估可靠性", "action": "evaluate", "priority": 0.8, "dependencies": ["t1"]},
                {"id": "t3", "description": "整理摘要", "action": "summarize", "priority": 0.7, "dependencies": ["t2"]},
            ]
        ))
        
        # 代碼開發模板
        self.register(TaskTemplate(
            name="code_development",
            description="代碼開發與測試",
            pattern=["代碼", "code", "實現", "implement", "開發", "develop", "測試", "test"],
            subtasks=[
                {"id": "t1", "description": "設計架構", "action": "design", "priority": 0.9},
                {"id": "t2", "description": "實現功能", "action": "implement", "priority": 0.8, "dependencies": ["t1"]},
                {"id": "t3", "description": "單元測試", "action": "unit_test", "priority": 0.7, "dependencies": ["t2"]},
                {"id": "t4", "description": "整合測試", "action": "integration_test", "priority": 0.6, "dependencies": ["t2", "t3"]},
            ]
        ))

    def register(self, template: TaskTemplate) -> None:
        """註冊模板"""
        self.templates[template.name] = template
        logger.info(f"[TemplateLibrary] 已註冊: {template.name}")

    def find_matching(self, goal: str) -> Optional[TaskTemplate]:
        """尋找匹配目標的模板"""
        for template in self.templates.values():
            if template.matches(goal):
                return template
        return None


class TaskPlanner:
    """
    升級版任務規劃器 v2.0。
    
    核心功能：
    - 模板化任務分解
    - DAG 依賴管理
    - 優先度排程
    """

    def __init__(self):
        self.current_plan: Optional[ExecutionPlan] = None
        self.plan_history: List[ExecutionPlan] = []
        self.template_library = TaskTemplateLibrary()
        self.scheduler = PriorityScheduler()

    def create_plan(self, goal: str, context: Optional[Dict] = None) -> ExecutionPlan:
        """
        創建執行計劃。
        
        v3.0 新增：支持節律感知規劃。
        如果 context 中包含 rhythm_state，則根據相位調整規劃策略。
        """
        plan_id = f"plan_{int(time.time())}"
        plan = ExecutionPlan(id=plan_id, goal=goal)
        plan.dag = TaskDAG()

        # 提取節律狀態（v3.0 新增）
        rhythm_state = context.pop("rhythm_state", None) if context else None
        
        # 根據相位調整規劃策略（v3.0 新增）
        if rhythm_state:
            plan = self._apply_rhythm_strategy(plan, rhythm_state)
            logger.info(f"[Planner] 節律感知規劃: 相位={rhythm_state.phase}, 能量={rhythm_state.energy:.2f}")

        # 1. 尋找匹配的模板
        template = self.template_library.find_matching(goal)
        
        # 2. 基於模板分解目標
        if template:
            tasks = self._decompose_from_template(goal, template, context or {})
            logger.info(f"[Planner] 使用模板 '{template.name}' 分解目標: {goal}")
        else:
            tasks = self._decompose_generic(goal, context or {})
            logger.info(f"[Planner] 使用通用分解: {goal}")

        # 3. 構建 DAG
        for task in tasks:
            plan.tasks[task.id] = task
            plan.dag.add_task(task)

        # 4. 檢測環
        if plan.dag.has_cycles():
            logger.error("[Planner] 計劃包含循環依賴，中止")
            plan.state = PlanState.IDLE
            return plan

        # 5. 優先度排程 —— 生成波次
        try:
            plan.waves = self.scheduler.schedule(plan.dag)
        except ValueError as e:
            logger.error(f"[Planner] 排程失敗: {e}")
            plan.waves = []

        plan.state = PlanState.THINK
        self.current_plan = plan

        logger.info(
            f"[Planner] 計劃創建: {goal} "
            f"({len(plan.tasks)} 個任務, {len(plan.waves)} 個波次)"
        )
        return plan

    def _apply_rhythm_strategy(self, plan: ExecutionPlan, rhythm_state) -> ExecutionPlan:
        """
        根據節律狀態應用規劃策略。
        
        v3.0 新增：根據相位調整規劃方式。
        """
        phase = rhythm_state.phase
        
        if phase == "seed":
            # 播種期：增加規劃深度，不急於執行
            plan.strategy = {
                "max_parallelism": 1,
                "exploration_budget": 0.2,
                "depth_focus": "deep",
                "branching_factor": 2,
            }
            logger.debug("[Planner] 播種期策略: 深入分析，低並行")
            
        elif phase == "sprout":
            # 萌芽期：高並行探索
            plan.strategy = {
                "max_parallelism": 4,
                "exploration_budget": 0.8,
                "depth_focus": "broad",
                "branching_factor": 6,
            }
            logger.debug("[Planner] 萌芽期策略: 廣泛探索，高並行")
            
        elif phase == "bloom":
            # 綽放期：開始執行
            plan.strategy = {
                "max_parallelism": 2,
                "exploration_budget": 0.5,
                "depth_focus": "balanced",
                "branching_factor": 3,
            }
            logger.debug("[Planner] 綽放期策略: 平衡執行，中等並行")
            
        elif phase == "fruit":
            # 結果期：收斂和完成
            plan.strategy = {
                "max_parallelism": 1,
                "exploration_budget": 0.1,
                "depth_focus": "narrow",
                "branching_factor": 1,
            }
            logger.debug("[Planner] 結果期策略: 聚焦完成，無並行")
        
        else:
            plan.strategy = {"max_parallelism": 2, "exploration_budget": 0.5}
        
        return plan

    def _decompose_from_template(self, goal: str, template: TaskTemplate, context: Dict) -> List[TaskNode]:
        """基於模板分解任務"""
        tasks = []
        
        for subtask in template.subtasks:
            dependencies = set(subtask.get("dependencies", []))
            task = TaskNode(
                id=subtask.get("id", f"t_{len(tasks)}"),
                description=subtask.get("description", ""),
                action=subtask.get("action", "execute"),
                dependencies=dependencies,
                priority=subtask.get("priority", 0.5),
                parameters=context.copy(),
            )
            tasks.append(task)
        
        return tasks

    def _decompose_generic(self, goal: str, context: Dict) -> List[TaskNode]:
        """通用任務分解"""
        return [
            TaskNode(
                id="t1",
                description=f"執行: {goal}",
                action="execute",
                priority=0.7,
                parameters=context,
            )
        ]

    def get_executable_tasks(self) -> List[TaskNode]:
        """獲取當前可執行的任務（依賴滿足 + 優先度高）"""
        if not self.current_plan or not self.current_plan.dag:
            return []
        
        completed = {tid for tid, task in self.current_plan.tasks.items() if task.status == "completed"}
        ready = self.current_plan.dag.get_ready_tasks(completed)
        ready.sort(key=lambda t: t.priority, reverse=True)
        return ready

    def mark_task_complete(self, task_id: str, result: Any = None):
        """標記任務完成"""
        if self.current_plan and task_id in self.current_plan.tasks:
            task = self.current_plan.tasks[task_id]
            task.status = "completed"
            task.result = result
            task.completed_at = time.time()
            logger.info(f"[Planner] 任務完成: {task_id}")

    def mark_task_failed(self, task_id: str, error: str):
        """標記任務失敗"""
        if self.current_plan and task_id in self.current_plan.tasks:
            task = self.current_plan.tasks[task_id]
            task.status = "failed"
            task.error = error
            task.retry_count += 1
            logger.warning(f"[Planner] 任務失敗: {task_id} ({task.retry_count}/{task.max_retries})")

    def is_plan_complete(self) -> bool:
        """檢查計劃是否完成"""
        if not self.current_plan:
            return True
        return all(t.status == "completed" for t in self.current_plan.tasks.values())

    def has_failures(self) -> bool:
        """檢查是否有失敗任務"""
        if not self.current_plan:
            return False
        return any(t.status == "failed" for t in self.current_plan.tasks.values())

    def get_retryable_failures(self) -> List[TaskNode]:
        """獲取可重試的失敗任務"""
        if not self.current_plan:
            return []
        return [
            t for t in self.current_plan.tasks.values()
            if t.status == "failed" and t.retry_count < t.max_retries
        ]

    def get_plan_stats(self) -> Dict[str, Any]:
        """獲取計劃統計信息"""
        if not self.current_plan:
            return {}
        
        tasks = self.current_plan.tasks.values()
        return {
            "total_tasks": len(tasks),
            "completed": sum(1 for t in tasks if t.status == "completed"),
            "running": sum(1 for t in tasks if t.status == "running"),
            "failed": sum(1 for t in tasks if t.status == "failed"),
            "pending": sum(1 for t in tasks if t.status == "pending"),
            "waves": len(self.current_plan.waves),
        }
