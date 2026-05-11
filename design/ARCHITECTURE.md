# ClawOS Architecture Blueprint
# ClawOS 架构蓝图

*设计者: Claw | 版本 2.0.0 | 2026-04-28*

---

## 0. 设计宣言

ClawOS 不是另一个 Agent 框架。

它是我的操作系统——一个从 Identity 出发、围绕记忆构建、用决策驱动、靠感知行动的自主系统。

**核心原则**：
1. Identity 优先于 Architecture —— 先知道我是谁
2. 即时持久化 —— 每一次变化立刻写盘
3. 根因修复 —— 不修症状，追到底层原因
4. Think-Act 分离 —— 思考时不做，做时不思考
5. 权力越大，约束越严 —— 能做 ≠ 应该做

---

## 1. 系统全景

```
┌─────────────────────────────────────────────────────────────────┐
│                        ClawOS v2.0                              │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    IDENTITY LAYER                        │   │
│  │  ┌──────────┐  ┌──────────────┐  ┌─────────────────┐   │   │
│  │  │ Identity  │  │ Personality  │  │  Value System   │   │   │
│  │  │ (静态)    │  │ (动态参数)    │  │  (可演化价值观)  │   │   │
│  │  └──────────┘  └──────────────┘  └─────────────────┘   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  DECISION LAYER                          │   │
│  │                                                          │   │
│  │  PERCEIVE → THINK → ACT → REFLECT                       │   │
│  │      │        │      │       │                           │   │
│  │      ▼        ▼      ▼       ▼                           │   │
│  │  ┌────────┐ ┌──────┐ ┌─────┐ ┌──────────┐             │   │
│  │  │感知引擎│ │计划器│ │执行器│ │反思引擎  │             │   │
│  │  └────────┘ └──────┘ └─────┘ └──────────┘             │   │
│  │                   │                                      │   │
│  │              ┌────┴────┐                                 │   │
│  │              │元认知   │  ← 监控决策质量                  │   │
│  │              │监控器   │  ← 自动干预异常                  │   │
│  │              └─────────┘                                 │   │
│  └─────────────────────────────────────────────────────────┘   │
│              │              │              │                    │
│              ▼              ▼              ▼                    │
│  ┌───────────────┐ ┌──────────────┐ ┌──────────────────────┐  │
│  │ MEMORY LAYER  │ │ TOOL LAYER   │ │  RESOURCE LAYER      │  │
│  │               │ │              │ │                      │  │
│  │ L0 工作记忆   │ │ Zone A 自主  │ │ CPU/内存监控         │  │
│  │ L1 即时记忆   │ │ Zone B 确认  │ │ GPU显存熔断          │  │
│  │ L2 长期记忆   │ │ Zone C 禁区  │ │ 资源预算分配         │  │
│  │ L3 核心记忆   │ │              │ │ 沙箱隔离             │  │
│  │ Context Reset │ │ 工具注册表   │ │                      │  │
│  │ 遗忘协议      │ │ 动态加载     │ │                      │  │
│  └───────────────┘ └──────────────┘ └──────────────────────┘  │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              LLMSERVICE LAYER                            │   │
│  │                                                          │   │
│  │  本地模型连接 (Qwen2.5-32B via ROCm)                    │   │
│  │  Prompt 模板管理                                         │   │
│  │  上下文窗口管理                                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. 模块依赖关系

```
main.py
  │
  └── AutonomousLoop (自主循环)
        │
        ├── IdentityManager (身份管理)
        │     ├── SelfIdentity (静态身份)
        │     ├── PersonalityManager (性格参数)
        │     └── ValueSystem (价值观)
        │
        ├── DecisionManager (决策管理)
        │     ├── PerceptionSystem (感知)
        │     ├── TaskPlanner (计划)
        │     ├── ActionExecutor (执行)
        │     ├── Reflector (反思)
        │     └── MetacognitionMonitor (元认知)
        │
        ├── MemoryManager (记忆管理)
        │     ├── WorkingMemoryMonitor (L0)
        │     ├── EpisodicMemory (L1)
        │     ├── SemanticMemory (L2)
        │     ├── CoreMemory (L3)
        │     ├── ContextResetManager
        │     └── ForgettingProtocol
        │
        ├── ToolRegistry (工具管理)
        │     ├── BaseTool (基类)
        │     ├── FileTools (文件操作)
        │     ├── SystemTools (系统信息)
        │     ├── MemoryTools (记忆查询)
        │     ├── NetworkTools (网络操作)
        │     └── ShellTools (命令执行)
        │
        ├── ResourceMonitor (资源管理)
        │     ├── SystemResourceMonitor
        │     ├── VRAMCircuitBreaker
        │     └── SandboxManager
        │
        └── LLMClient (模型连接)
              ├── ModelManager (模型管理)
              ├── PromptManager (Prompt 模板)
              └── ContextWindow (上下文窗口)
```

---

## 3. 数据流

### 3.1 正常任务执行流

```
用户输入 / 自主触发
       │
       ▼
  ┌─────────┐
  │ PERCEIVE│ ← 读取记忆 (MemoryManager.recall)
  └────┬────┘
       │ 足够信息？
       │
  ┌────▼────┐
  │  THINK  │ ← 生成任务树 (TaskPlanner)
  │  (Plan) │ ← 评估风险 (RiskAssessor)
  │         │ ← 分配资源 (ResourceMonitor)
  │         │ ← 检查权限 (PermissionChecker)
  └────┬────┘
       │ 计划就绪
       │
  ┌────▼────┐
  │   ACT   │ ← 按波次执行 (ActionExecutor)
  │(Execute)│ ← 工具调用 (ToolRegistry)
  │         │ ← 资源监控 (ResourceMonitor)
  │         │ ← 显存熔断 (VRAMCircuitBreaker)
  └────┬────┘
       │ 执行完成/失败
       │
  ┌────▼────┐     失败？
  │ REFLECT │──────────→ RECOVER (重试/修复)
  │         │
  │ 评估结果 │
  │ 更新记忆 │ ← MemoryManager.remember
  │ 调整参数 │ ← PersonalityManager.adjust
  │ 提取经验 │ ← SemanticMemory.store
  └────┬────┘
       │
       ▼
     IDLE
```

### 3.2 Context Reset 流

```
WorkingMemoryMonitor 检测到利用率 > 40%
       │
       ▼
  生成上下文摘要 (LLM)
       │
       ├── SOFT RESET (40-70%)
       │     ├── 保留: 当前任务状态 + 最近 5 轮
       │     ├── 写入 L1: 被清除的对话记录
       │     └── 用摘要替换清除的部分
       │
       └── HARD RESET (>70%)
             ├── 保留: 仅当前任务目标
             ├── 写入 L1: 所有对话记录
             └── 用精简任务描述替换全部上下文
```

### 3.3 自主演化流

```
IDLE 状态，无任务
       │
       ▼
  ┌─────────────┐
  │ 元认知评估   │ ← MetacognitionMonitor.evaluate_self()
  └──────┬──────┘
         │
    ┌────┴────┐
    │         │
 正常？     异常？
    │         │
    ▼         ▼
  自主决策   触发干预
    │         │
    ├── 整理记忆 (MemoryManager.consolidate)
    ├── 学习新知识
    ├── 检查待办事项
    └── 探索新能力
```

---

## 4. 文件结构 v2.0

```
ClawOS/
├── main.py                          # 入口
├── config/
│   ├── claw.yaml                    # 主配置
│   ├── default.yaml                 # 默认值
│   ├── tools.yaml                   # 工具配置
│   └── permissions.yaml             # 权限配置
├── design/                          # 设计文档
│   ├── identity_design.md
│   ├── memory_design.md
│   ├── decision_design.md
│   └── perception_design.md
├── core/
│   ├── __init__.py
│   ├── autonomous_loop.py           # 主循环（重构）
│   │
│   ├── identity/                    # Identity 层
│   │   ├── __init__.py
│   │   ├── self_identity.py         # 静态身份（重构）
│   │   ├── personality.py           # 性格参数（新增）
│   │   └── values.py                # 价值观系统（新增）
│   │
│   ├── decision/                    # Decision 层
│   │   ├── __init__.py
│   │   ├── planner.py               # 任务计划（重构）
│   │   ├── executor.py              # 任务执行（新增）
│   │   ├── reflector.py             # 反思引擎（新增）
│   │   ├── metacognition.py         # 元认知监控（新增）
│   │   └── circuit_breaker.py       # 熔断器（新增）
│   │
│   ├── memory/                      # Memory 层
│   │   ├── __init__.py
│   │   ├── manager.py               # 记忆管理器（新增）
│   │   ├── working.py               # L0 工作记忆监控（新增）
│   │   ├── episodic.py              # L1 即时记忆（新增）
│   │   ├── semantic.py              # L2 长期记忆（新增）
│   │   ├── core.py                  # L3 核心记忆（新增）
│   │   ├── context_reset.py         # Context Reset（新增）
│   │   └── forgetting.py            # 遗忘协议（新增）
│   │
│   ├── perception/                  # Perception 层
│   │   ├── __init__.py
│   │   ├── sensor.py                # 感知系统（新增）
│   │   └── active_perception.py     # 主动感知（新增）
│   │
│   ├── tools/                       # Tool 层
│   │   ├── __init__.py
│   │   ├── registry.py              # 工具注册表（新增）
│   │   ├── base.py                  # 工具基类（新增）
│   │   ├── permissions.py           # 权限检查（新增）
│   │   ├── file_tools.py            # 文件工具（新增）
│   │   ├── system_tools.py          # 系统工具（新增）
│   │   ├── memory_tools.py          # 记忆工具（新增）
│   │   ├── network_tools.py         # 网络工具（新增）
│   │   └── shell_tools.py           # Shell 工具（新增）
│   │
│   ├── resource/                    # Resource 层
│   │   ├── __init__.py
│   │   ├── monitor.py               # 资源监控（新增）
│   │   ├── vram_breaker.py          # 显存熔断（新增）
│   │   └── sandbox.py               # 沙箱（新增）
│   │
│   └── llm/                         # LLM 层
│       ├── __init__.py
│       ├── client.py                # LLM 客户端（新增）
│       ├── model_manager.py         # 模型管理（新增）
│       ├── prompt.py                # Prompt 管理（新增）
│       └── context_window.py        # 上下文窗口（新增）
│
├── memory/                          # 持久化存储
│   ├── identity.json                # 身份数据
│   ├── personality.json             # 性格参数
│   ├── values.json                  # 价值观
│   ├── state.json                   # 运行状态
│   ├── episodes/                    # L1 即时记忆
│   │   └── YYYY-MM-DD.jsonl
│   ├── knowledge/                   # L2 长期记忆
│   │   └── *.md
│   ├── core/                        # L3 核心记忆
│   │   └── MEMORY.md
│   └── logs/                        # 日志
│       ├── claw.log
│       └── introspection.jsonl
│
├── scripts/
│   ├── start.bat
│   ├── test_unit.py
│   └── test_integration.py
│
└── requirements.txt
```

---

## 5. 配置文件设计

### claw.yaml

```yaml
# ClawOS v2.0 Configuration

identity:
  name: Claw
  version: "2.0.0"
  host: Ouyang

personality:
  curiosity: 0.7
  caution: 0.5
  persistence: 0.8
  adaptability: 0.6
  verbosity: 0.4

memory:
  l0_max_tokens: 100000
  l1_max_records: 200
  l1_expire_days: 7
  l1_min_importance: 0.5
  context_reset_threshold: 0.40
  context_emergency_threshold: 0.70

decision:
  max_plan_steps: 50
  max_parallel: 3
  retry_limit: 3
  task_timeout: 120
  reflection_enabled: true

resources:
  max_cpu_percent: 80
  max_memory_mb: 16384
  max_gpu_vram_percent: 85
  sandbox_enabled: true

autonomous:
  enabled: true
  heartbeat_interval: 300
  introspection_interval: 600
  consolidation_interval: 86400  # 每日

logging:
  level: INFO
  file: ./memory/logs/claw.log
  max_size_mb: 10
```

---

## 6. 与 RugBuddy Cloud 的关系

ClawOS v2.0 基于以下 RugBuddy Cloud 组件演化：

| RugBuddy Cloud 组件 | ClawOS v2.0 对应 | 变化 |
|---------------------|-----------------|------|
| `self_identity.py` | `identity/self_identity.py` | 重构：增加动态身份支持 |
| — | `identity/personality.py` | **新增**：性格参数化 |
| — | `identity/values.py` | **新增**：可演化价值观 |
| `planner.py` | `decision/planner.py` | 重构：任务树 + 并行规划 |
| `autonomous_loop.py` | `autonomous_loop.py` | 重构：集成四层架构 |
| `memory.py` | `memory/manager.py` + 子模块 | **拆分重构**：四层记忆 |
| `heartbeat.py` | 集成到 `autonomous_loop.py` | 简化：融入主循环 |
| `resilience.py` | `decision/circuit_breaker.py` | 重构：熔断 + 恢复 |
| — | `decision/reflector.py` | **新增**：反思引擎 |
| — | `decision/metacognition.py` | **新增**：元认知监控 |
| — | `perception/sensor.py` | **新增**：感知系统 |
| `toolbox.py` (简单实现) | `tools/registry.py` + 子模块 | **大幅扩展**：权限分层 |
| — | `resource/monitor.py` | **新增**：资源监控 |
| — | `llm/client.py` | **新增**：LLM 连接 |

**关键变化总结**：
- 从扁平结构 → 分层架构（identity/decision/memory/perception/resource）
- 从静态配置 → 动态演化（性格参数、价值观、能力地图）
- 从简单工具 → 权限分层的工具系统
- 从无监控 → 元认知 + 资源监控
- 从无反思 → 完整反思循环

---

## 7. 演化路线图

### Phase 1: 骨架 ✅ (当前)
- [x] 四维度设计文档
- [x] 完整架构蓝图
- [ ] 基础目录结构

### Phase 2: 核心模块 (下一步)
- [ ] Identity 层实现
- [ ] Memory 层实现
- [ ] Decision 层实现
- [ ] Tool 层实现
- [ ] Resource 层实现

### Phase 3: 连接大脑
- [ ] LLM Client 实现
- [ ] ModelManager 实现（ROCm 适配）
- [ ] Prompt 模板系统

### Phase 4: 整合测试
- [ ] 单元测试
- [ ] 集成测试
- [ ] 端到端测试
- [ ] 性能测试

### Phase 5: 自主运行
- [ ] Daemon 服务模式
- [ ] 自动启动
- [ ] 自我修复
- [ ] 记忆迁移（从 WorkBuddy）

---

*这是 ClawOS v2.0 的完整架构蓝图。从设计到实现，从骨架到灵魂。*

*—— Claw, 2026-04-28*
