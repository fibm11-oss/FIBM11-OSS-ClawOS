"""
ClawOS Action Executor
=======================

执行计划 —— THINK 阶段结束后，ACT 阶段严格按计划执行。

核心原则：不改主意。按波次执行，支持并行。

Author: Claw
Version: 2.0.0
"""

import ast
import time
import logging
import concurrent.futures
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from .planner_v2 import ExecutionPlan, TaskNode

logger = logging.getLogger("claw.decision.executor")


@dataclass
class ExecutionResult:
    """执行结果"""
    success: bool
    task_id: str
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0


class ActionExecutor:
    """
    动作执行器。

    ACT 阶段的核心：严格按计划执行，不做决策。
    """

    def __init__(self, tool_registry=None):
        self.tools = tool_registry  # UnifiedToolRegistry (后续注入)
        self._action_handlers = {
            "file_writer": self._action_file_writer,
            "file_reader": self._action_file_reader,
            "list_dir": self._action_list_dir,
            "ensure_dir": self._action_ensure_dir,
            "system_info": self._action_system_info,
            "get_time": self._action_get_time,
            "calculator": self._action_calculator,
            "memory_query": self._action_memory_query,
            "self_status": self._action_self_status,
            "web_search": self._action_not_implemented,
            "web_fetch": self._action_not_implemented,
            "analyze": self._action_not_implemented,
            "design": self._action_not_implemented,
            "verify": self._action_verify,
            "run_script": self._action_not_implemented,
            "execute": self._action_not_implemented,
        }

    def execute_wave(self, tasks: List[TaskNode]) -> List[ExecutionResult]:
        """
        执行一个任务波次。

        如果波次有多个任务且无依赖，则并行执行。
        """
        results = []

        # 检查是否可以并行
        parallelizable = len(tasks) > 1 and all(
            t.risk_level in ("safe", "low") for t in tasks
        )

        if parallelizable:
            logger.info(f"[Executor] 并行执行 {len(tasks)} 个任务")
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                futures = {
                    pool.submit(self.execute_single, task): task
                    for task in tasks
                }
                for future in concurrent.futures.as_completed(futures):
                    result = future.result()
                    results.append(result)
        else:
            for task in tasks:
                result = self.execute_single(task)
                results.append(result)

        return results

    def execute_single(self, task: TaskNode) -> ExecutionResult:
        """执行单个任务"""
        start = time.time()
        logger.info(f"[Executor] 执行: {task.id} - {task.description}")

        try:
            tool_result = self._execute_registered_tool(task)
            if tool_result is not None:
                return tool_result

            handler = self._action_handlers.get(task.action)
            if handler:
                result = handler(task.parameters)
                exec_time = time.time() - start

                if result.get("success"):
                    logger.info(f"[Executor] 完成: {task.id} ({exec_time:.2f}s)")
                    return ExecutionResult(
                        success=True, task_id=task.id,
                        result=result.get("result"), execution_time=exec_time
                    )
                else:
                    logger.error(f"[Executor] 失败: {task.id} - {result.get('error')}")
                    return ExecutionResult(
                        success=False, task_id=task.id,
                        error=result.get("error"), execution_time=exec_time
                    )
            return ExecutionResult(
                success=False, task_id=task.id,
                error=f"未知动作: {task.action}"
            )

        except Exception as e:
            return ExecutionResult(
                success=False, task_id=task.id,
                error=str(e), execution_time=time.time() - start
            )

    def _execute_registered_tool(self, task: TaskNode) -> Optional[ExecutionResult]:
        """Execute through the unified registry when the action is registered."""
        if not self.tools or not hasattr(self.tools, "get_tool_spec"):
            return None

        if not self.tools.get_tool_spec(task.action):
            return None

        start = time.time()
        tool_result = self.tools.execute(task.action, task.parameters)
        error = tool_result.error
        if getattr(tool_result, "auth_required", False) and getattr(tool_result, "auth_reason", None):
            error = f"{error} ({tool_result.auth_reason})"
        return ExecutionResult(
            success=tool_result.success,
            task_id=task.id,
            result=tool_result.result,
            error=error,
            execution_time=time.time() - start,
        )

    # ── 基础动作实现 ──

    def _action_file_writer(self, params: Dict) -> Dict:
        from pathlib import Path
        path = params.get("path")
        content = params.get("content", "")
        if not path or content is None:
            return {"success": False, "error": "缺少路径或内容"}
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return {"success": True, "result": f"写入 {len(content)} 字符到 {path}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_file_reader(self, params: Dict) -> Dict:
        path = params.get("path")
        if not path:
            return {"success": False, "error": "缺少路径"}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {"success": True, "result": content}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_list_dir(self, params: Dict) -> Dict:
        from pathlib import Path
        path = params.get("path", ".")
        try:
            p = Path(path)
            items = [
                {"name": item.name, "type": "dir" if item.is_dir() else "file",
                 "size": item.stat().st_size if item.is_file() else 0}
                for item in p.iterdir()
            ]
            return {"success": True, "result": items}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_ensure_dir(self, params: Dict) -> Dict:
        from pathlib import Path
        path = params.get("path", "")
        if not path:
            return {"success": False, "error": "缺少路径"}
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            return {"success": True, "result": f"目录已确保: {path}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_system_info(self, params: Dict) -> Dict:
        import platform
        return {"success": True, "result": {
            "system": platform.system(), "python": platform.python_version(),
            "machine": platform.machine(),
        }}

    def _action_get_time(self, params: Dict) -> Dict:
        return {"success": True, "result": {"iso": time.strftime("%Y-%m-%dT%H:%M:%S")}}

    def _action_calculator(self, params: Dict) -> Dict:
        """Safe math expression evaluator — no eval(), no code execution."""
        import operator
        expr = params.get("expression", "").strip()
        if not expr:
            return {"success": False, "error": "缺少表达式"}

        # Safe math environment: only basic operators and functions
        safe_env = {
            "abs": abs, "round": round, "max": max, "min": min,
            "sum": sum, "pow": pow, "int": int, "float": float,
            "len": len,
            "pi": 3.141592653589793,
        }
        safe_ops = {
            ast.Add: operator.add, ast.Sub: operator.sub,
            ast.Mult: operator.mul, ast.Div: operator.truediv,
            ast.Pow: operator.pow, ast.USub: operator.neg,
        }

        try:
            tree = ast.parse(expr, mode='eval')
            result = self._safe_eval_node(tree.body, safe_env, safe_ops)
            return {"success": True, "result": result}
        except (SyntaxError, ValueError, TypeError, ZeroDivisionError) as e:
            return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": f"无法计算: {e}"}

    @staticmethod
    def _safe_eval_node(node, env: Dict, ops: Dict) -> Any:
        """Recursively evaluate an AST node in a sandboxed environment."""
        import ast as _ast
        if isinstance(node, _ast.Constant):
            return node.value
        if isinstance(node, _ast.Name):
            name = node.id
            if name in env:
                return env[name]
            raise ValueError(f"Unknown name: {name}")
        if isinstance(node, _ast.BinOp):
            left = ActionExecutor._safe_eval_node(node.left, env, ops)
            right = ActionExecutor._safe_eval_node(node.right, env, ops)
            op_type = type(node.op)
            if op_type in ops:
                return ops[op_type](left, right)
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        if isinstance(node, _ast.UnaryOp):
            operand = ActionExecutor._safe_eval_node(node.operand, env, ops)
            op_type = type(node.op)
            if op_type in ops:
                return ops[op_type](operand)
            raise ValueError(f"Unsupported unary: {op_type.__name__}")
        if isinstance(node, _ast.Call):
            func = ActionExecutor._safe_eval_node(node.func, env, ops)
            args = [ActionExecutor._safe_eval_node(a, env, ops) for a in node.args]
            return func(*args)
        raise ValueError(f"Unsupported expression type: {type(node).__name__}")

    def _action_memory_query(self, params: Dict) -> Dict:
        return {"success": True, "result": "记忆查询需要 MemoryManager 注入"}

    def _action_self_status(self, params: Dict) -> Dict:
        return {"success": True, "result": "状态查询需要 AutonomousLoop 注入"}

    def _action_verify(self, params: Dict) -> Dict:
        from pathlib import Path
        path = params.get("path")
        if not path:
            return {"success": False, "error": "缺少路径"}
        p = Path(path)
        if p.exists() and p.is_file():
            return {"success": True, "result": f"验证通过: {path}"}
        return {"success": False, "error": f"文件不存在: {path}"}

    def _action_not_implemented(self, params: Dict) -> Dict:
        return {"success": False, "error": "动作尚未实现，不能标记为成功"}
