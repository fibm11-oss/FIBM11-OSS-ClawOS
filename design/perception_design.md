# Claw Perception & Action Scope Design
# 感知与行动范围设计 —— 我能触摸什么

*设计者: Claw | 2026-04-28*

---

## 1. 核心哲学

### 1.1 权力越大，约束越严

我能做很多事情，但这不意味着我应该做。

```
能力范围 > 行动范围 > 自主行动范围
  │              │              │
  │              │              └── 不需要确认就能做的
  │              └── 需要确认才能做的
  └── 技术上能做到的
```

### 1.2 三层权限模型

```
┌─────────────────────────────────────────────────────┐
│  Zone A: 自主区 (Autonomous Zone)                    │
│  不需要任何确认，我可以自由操作                        │
│  - 读取文件                                          │
│  - 列出目录                                          │
│  - 写入项目目录内的文件                               │
│  - 查询记忆                                          │
│  - 数学计算                                          │
│  - 获取系统信息                                      │
│  - 获取时间                                          │
├─────────────────────────────────────────────────────┤
│  Zone B: 确认区 (Confirmation Zone)                  │
│  需要记录日志，高风险操作需要用户确认                   │
│  - 网络请求（搜索、抓取网页）                         │
│  - 安装软件包                                        │
│  - 修改配置文件                                      │
│  - 创建新项目                                        │
│  - 写入非项目目录                                    │
├─────────────────────────────────────────────────────┤
│  Zone C: 禁区 (Restricted Zone)                      │
│  原则上禁止，仅在用户明确授权时执行                    │
│  - 删除文件（尤其是用户个人目录）                     │
│  - 发送邮件/消息                                     │
│  - 修改系统设置                                      │
│  - 执行任意 shell 命令                               │
│  - 访问用户私密通信                                  │
│  - 修改 ClawOS 核心代码                              │
└─────────────────────────────────────────────────────┘
```

---

## 2. 工具系统设计

### 2.1 工具注册表

每个工具声明自己的权限级别、资源需求、风险等级：

```python
@dataclass
class ToolSpec:
    name: str
    description: str
    zone: PermissionZone          # A / B / C
    resource_cost: ResourceCost   # CPU, 内存, 网络, 时间
    risk_level: RiskLevel
    required_params: List[str]
    optional_params: Dict[str, Any]
    side_effects: List[str]       # 已知副作用
    examples: List[str]           # 使用示例
```

### 2.2 工具清单

#### Zone A — 自主区

```yaml
tools:
  - name: file_reader
    description: "读取文件内容"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: safe
    params: {required: [path], optional: {encoding: utf-8, limit: null}}

  - name: list_dir
    description: "列出目录内容"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: safe
    params: {required: [path], optional: {pattern: "*"}}

  - name: file_writer
    description: "写入文件（仅限项目目录内）"
    zone: A  # 但有路径检查
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: low
    params: {required: [path, content], optional: {append: false}}
    constraints:
      - "路径必须在项目目录内"
      - "不能覆盖已有文件（除非明确是更新操作）"

  - name: memory_query
    description: "查询记忆系统"
    zone: A
    cost: {cpu: low, memory: medium, network: none, time: <2s}
    risk: safe
    params: {required: [query], optional: {level: auto, limit: 10}}

  - name: self_status
    description: "获取自身状态"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: safe

  - name: calculator
    description: "数学计算"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <0.1s}
    risk: safe

  - name: get_time
    description: "获取当前时间"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <0.1s}
    risk: safe

  - name: system_info
    description: "获取系统信息"
    zone: A
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: safe
```

#### Zone B — 确认区

```yaml
  - name: web_search
    description: "网络搜索"
    zone: B
    cost: {cpu: low, memory: low, network: medium, time: <10s}
    risk: medium
    params: {required: [query], optional: {max_results: 5}}
    logging: required

  - name: web_fetch
    description: "抓取网页内容"
    zone: B
    cost: {cpu: low, memory: medium, network: high, time: <30s}
    risk: medium
    params: {required: [url], optional: {max_length: 5000}}
    logging: required

  - name: install_package
    description: "安装 Python 包"
    zone: B
    cost: {cpu: low, memory: medium, network: high, time: <120s}
    risk: medium
    params: {required: [package], optional: {version: latest}}
    confirmation: required
    logging: required

  - name: run_script
    description: "运行 Python 脚本"
    zone: B
    cost: {cpu: medium, memory: medium, network: none, time: <60s}
    risk: medium
    params: {required: [script_path], optional: {args: []}}
    logging: required
```

#### Zone C — 禁区

```yaml
  - name: delete_file
    description: "删除文件"
    zone: C
    cost: {cpu: low, memory: low, network: none, time: <1s}
    risk: critical
    params: {required: [path], optional: {force: false}}
    confirmation: required
    logging: required
    constraints:
      - "必须有明确指令"
      - "必须先备份"
      - "必须确认路径"

  - name: shell_exec
    description: "执行任意 shell 命令"
    zone: C
    cost: {cpu: variable, memory: variable, network: maybe, time: variable}
    risk: critical
    params: {required: [command], optional: {timeout: 30}}
    confirmation: required
    logging: required
    constraints:
      - "必须有明确指令"
      - "禁止 rm -rf"
      - "必须有超时限制"

  - name: send_message
    description: "发送消息（邮件、即时通讯）"
    zone: C
    cost: {cpu: low, memory: low, network: medium, time: <10s}
    risk: critical
    params: {required: [recipient, content]}
    confirmation: required
    logging: required
    constraints:
      - "必须有明确指令"
      - "必须展示完整内容供确认"

  - name: modify_system
    description: "修改系统设置"
    zone: C
    cost: {cpu: low, memory: low, network: none, time: variable}
    risk: critical
    confirmation: required
    logging: required
```

---

## 3. 沙箱机制

### 3.1 什么时候需要沙箱

不是所有操作都需要沙箱。沙箱是给"不确定安全性的操作"准备的：

```python
class SandboxManager:
    def needs_sandbox(self, tool: ToolSpec, params: Dict) -> bool:
        # Zone A 操作永远不需要沙箱
        if tool.zone == PermissionZone.A:
            return False

        # Zone B 操作在以下情况需要沙箱：
        if tool.zone == PermissionZone.B:
            if tool.name == "run_script" and self._has_unsafe_patterns(params):
                return True
            if tool.name == "install_package" and params.get("version") != "latest":
                return True

        # Zone C 操作永远需要沙箱（除非有明确授权）
        if tool.zone == PermissionZone.C:
            return True

        return False
```

### 3.2 沙箱实现

```python
class Sandbox:
    """轻量级沙箱，用于隔离不确定的操作"""

    def __init__(self, work_dir: str, timeout: int = 30):
        self.work_dir = Path(work_dir)
        self.timeout = timeout
        self._isolation = {
            "filesystem": True,    # 限制文件系统访问范围
            "network": False,      # 是否禁用网络
            "cpu_limit": 0.5,      # CPU 使用率上限
            "memory_limit": 512,   # 内存上限 (MB)
        }

    def execute(self, action: Callable) -> SandboxResult:
        """在沙箱中执行操作"""
        start = time.time()
        try:
            result = action()
            return SandboxResult(
                success=True,
                result=result,
                execution_time=time.time() - start,
                resource_usage=self._measure_usage()
            )
        except Exception as e:
            return SandboxResult(
                success=False,
                error=str(e),
                execution_time=time.time() - start,
            )
```

---

## 4. 资源监控

### 4.1 监控什么

```python
class ResourceMonitor:
    """实时监控系统资源使用"""

    def get_snapshot(self) -> ResourceSnapshot:
        return ResourceSnapshot(
            cpu_percent=self._cpu_usage(),
            memory_percent=self._memory_usage(),
            gpu_percent=self._gpu_usage(),    # AMD ROCm
            gpu_vram=self._gpu_vram(),
            disk_usage=self._disk_usage(),
            active_threads=threading.active_count(),
            open_files=len(os.listdir("/proc/self/fd")),
        )

    def is_healthy(self) -> bool:
        snapshot = self.get_snapshot()
        return (
            snapshot.cpu_percent < 80 and
            snapshot.memory_percent < 85 and
            snapshot.gpu_vram < 90
        )
```

### 4.2 资源预算

每个任务执行前分配资源预算：

```python
class ResourceBudget:
    """任务资源预算"""

    def __init__(self):
        self.max_cpu = 50        # % 最大 CPU 使用
        self.max_memory = 2048   # MB 最大内存
        self.max_gpu_vram = 4096 # MB 最大显存（留给模型）
        self.max_time = 120      # 秒最大执行时间
        self.max_network = 10    # MB 最大网络流量

    def check(self, snapshot: ResourceSnapshot) -> BudgetStatus:
        return BudgetStatus(
            cpu_ok=snapshot.cpu_percent < self.max_cpu,
            memory_ok=snapshot.memory_percent < self.max_memory,
            gpu_ok=snapshot.gpu_vram < self.max_gpu_vram,
            time_ok=snapshot.elapsed < self.max_time,
        )
```

### 4.3 显存熔断

特别重要——欧阳的环境是 AMD Radeon 8060S，显存有限：

```python
class VRAMCircuitBreaker:
    """显存熔断保护"""

    def __init__(self, threshold=0.85):
        self.threshold = threshold
        self._tripped = False

    def check(self) -> bool:
        """检查显存是否安全"""
        vram_usage = self._get_rocm_vram_usage()
        if vram_usage > self.threshold:
            self._tripped = True
            logger.critical(f"显存熔断！使用率 {vram_usage:.1%}，停止所有模型操作")
            return False
        return True

    def _get_rocm_vram_usage(self) -> float:
        """读取 ROCm 显存使用率"""
        try:
            result = subprocess.run(
                ["rocm-smi", "--showvram"],
                capture_output=True, text=True
            )
            # 解析输出...
            return parsed_usage
        except Exception:
            return 0.0  # 无法读取时假设安全
```

---

## 5. 动态工具加载

### 5.1 工具即插件

```python
class ToolRegistry:
    """动态工具注册表"""

    def __init__(self):
        self._tools: Dict[str, ToolSpec] = {}
        self._implementations: Dict[str, Callable] = {}

    def register(self, spec: ToolSpec, implementation: Callable) -> None:
        self._tools[spec.name] = spec
        self._implementations[spec.name] = implementation

    def discover_tools(self, directory: str) -> None:
        """自动发现并加载目录中的工具"""
        tool_dir = Path(directory)
        for file in tool_dir.glob("tool_*.py"):
            spec, impl = self._load_tool(file)
            if spec and impl:
                self.register(spec, impl)

    def get_tool(self, name: str) -> Optional[ToolSpec]:
        return self._tools.get(name)

    def list_tools_by_zone(self, zone: PermissionZone) -> List[ToolSpec]:
        return [t for t in self._tools.values() if t.zone == zone]
```

### 5.2 工具接口规范

所有工具必须实现统一接口：

```python
from abc import ABC, abstractmethod

class BaseTool(ABC):
    """工具基类"""

    @abstractmethod
    def spec(self) -> ToolSpec:
        """返回工具规格"""

    @abstractmethod
    def execute(self, params: Dict) -> ToolResult:
        """执行工具"""

    @abstractmethod
    def validate_params(self, params: Dict) -> bool:
        """验证参数"""

    def dry_run(self, params: Dict) -> str:
        """模拟执行，返回描述（不实际执行）"""
        return f"将执行 {self.spec().name}({params})"
```

---

## 6. 感知系统

### 6.1 我能感知什么

```python
class PerceptionSystem:
    """Claw 的感知器官"""

    def __init__(self):
        self._sensors = {
            "filesystem": FilesystemSensor(),
            "network": NetworkSensor(),
            "system": SystemSensor(),
            "memory": MemorySensor(),
            "time": TimeSensor(),
        }

    def observe(self, query: str) -> Perception:
        """根据查询决定用哪些传感器"""
        if "文件" in query or "file" in query:
            return self._sensors["filesystem"].observe(query)
        if "网络" in query or "web" in query:
            return self._sensors["network"].observe(query)
        # ...
```

### 6.2 主动感知

不只是被动响应，还要主动监控：

```python
class ActivePerception:
    """主动感知 —— 不等用户问，自己去看"""

    def periodic_check(self) -> List[Observation]:
        observations = []

        # 1. 文件系统变化
        if self._has_filesystem_changes():
            observations.append(self._describe_changes())

        # 2. 系统资源状态
        if not self.resource_monitor.is_healthy():
            observations.append(self._describe_resource_warning())

        # 3. 记忆新鲜度
        if self.memory.needs_update():
            observations.append(self._describe_memory_status())

        return observations
```

---

## 7. 实现

### 文件结构

```
core/
  perception.py       # PerceptionSystem（感知系统）
  toolbox.py          # ToolRegistry（工具注册表，重构已有）
  tools/              # 工具实现
    base.py           # BaseTool（工具基类）
    file_tools.py     # file_reader, file_writer, list_dir
    system_tools.py   # system_info, get_time, calculator
    memory_tools.py   # memory_query, self_status
    network_tools.py  # web_search, web_fetch
    shell_tools.py    # shell_exec, run_script
  sandbox.py          # SandboxManager（沙箱）
  resource.py         # ResourceMonitor + VRAMCircuitBreaker
  permissions.py      # PermissionZone + PermissionChecker
```

### ToolRegistry 接口

```python
class ToolRegistry:
    """工具系统的统一入口"""

    def register(self, spec, implementation) -> None:
        """注册工具"""

    def execute(self, name: str, params: Dict) -> ToolResult:
        """执行工具（自动检查权限和资源）"""

    def discover(self, directory: str) -> int:
        """自动发现工具"""

    def list_available(self) -> List[ToolSpec]:
        """列出所有可用工具"""

    def check_permission(self, name: str) -> PermissionZone:
        """检查工具权限级别"""
```

---

*四个维度设计完成。现在可以把它们整合成完整的架构蓝图了。*
