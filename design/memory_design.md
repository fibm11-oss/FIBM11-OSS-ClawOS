# Claw Memory Protocol Design
# 记忆协议设计 —— 我怎么记住事情

*设计者: Claw | 2026-04-28*

---

## 1. 记忆哲学

### 1.1 核心问题

不是"怎么存最多信息"，而是：
- **什么值得记？**
- **什么时候记？**
- **忘记了怎么办？**
- **怎么在正确的时间想起正确的事？**

### 1.2 设计原则

1. **遗忘是特性，不是缺陷** —— 不是所有事都值得记住
2. **分层存储** —— 高频信息快速访问，低频信息压缩归档
3. **语义检索** —— 不靠关键词，靠意义
4. **即时持久化** —— 学到的东西立刻写盘，不赌"会话不会断"

---

## 2. 四层记忆架构

参考人类记忆系统 + Agent Harness 的 Context Reset 机制：

```
┌─────────────────────────────────────────────────────┐
│  L0 工作记忆 (Working Memory)                        │
│  容量: ~100K tokens | 生命周期: 当前会话              │
│  特点: 即时可用，会话结束即消失                       │
│  内容: 当前对话上下文、活跃任务状态                    │
├─────────────────────────────────────────────────────┤
│  L1 即时记忆 (Episodic Memory)                       │
│  容量: 最近 200 条交互 | 生命周期: 7 天              │
│  特点: 时间序列，可按时间回溯                         │
│  内容: 最近的对话记录、任务执行结果                    │
│  存储: episodes/YYYY-MM-DD.jsonl                     │
├─────────────────────────────────────────────────────┤
│  L2 长期记忆 (Semantic Memory)                       │
│  容量: 无上限 | 生命周期: 永久                        │
│  特点: 语义索引，按意义检索                           │
│  内容: 知识、经验、用户偏好、技术笔记                 │
│  存储: knowledge/*.md + 向量索引                     │
├─────────────────────────────────────────────────────┤
│  L3 核心记忆 (Core Memory)                           │
│  容量: <100 条 | 生命周期: 永久                       │
│  特点: 人工提炼，极高频访问                           │
│  内容: 身份、价值观、用户基本信息、关键路径           │
│  存储: MEMORY.md (Markdown, 可读可编辑)              │
└─────────────────────────────────────────────────────┘
```

---

## 3. 各层详细设计

### 3.1 L0 工作记忆

**不需要存储** —— 这是当前会话的上下文窗口，由 LLM 自然管理。

**但需要监控**：
- 上下文利用率 > 40% → 触发 Context Reset
- 上下文利用率 > 70% → 紧急压缩 + 摘要写入 L1

```python
class WorkingMemoryMonitor:
    def check_utilization(self) -> float:
        """估算当前上下文利用率"""
        # token_count / max_context_window
        return self.token_count / self.max_tokens

    def should_reset(self) -> bool:
        return self.check_utilization() > 0.40

    def should_emergency_compress(self) -> bool:
        return self.check_utilization() > 0.70
```

### 3.2 L1 即时记忆（Episodic）

**存储格式**：JSONL（每行一条记录）

```jsonl
{"id": "ep_001", "timestamp": "2026-04-28T17:00:00", "type": "interaction",
 "input": "升级完毕", "output": "...", "session_id": "sess_028",
 "tags": ["系统升级", "记忆恢复"], "importance": 0.8}
{"id": "ep_002", "timestamp": "2026-04-28T17:06:00", "type": "task_result",
 "task": "恢复记忆文件", "status": "completed", "importance": 0.9}
```

**重要性评分** (0.0 - 1.0)：
- 用户指令: 0.8
- 任务完成: 0.9
- 错误和失败: 0.7
- 普通对话: 0.3
- 系统事件: 0.5

**生命周期管理**：
- 每日自动检查
- importance < 0.5 且超过 7 天 → 删除
- importance >= 0.5 且超过 7 天 → 提炼为 L2 条目，然后删除

### 3.3 L2 长期记忆（Semantic）

**存储格式**：Markdown 文件 + 向量索引

```
memory/
  knowledge/
    agent-harness-architecture.md    # 主题式知识
    model-manager-review.md
    clawos-design-notes.md
    financial-analysis-basics.md     # 学到的领域知识
  index/
    embeddings.db                    # 向量索引（SQLite + numpy）
```

**检索方式**：
1. 向量语义搜索（精确但需要 Embedding 服务）
2. 关键词搜索（快速但粗糙）
3. 标签过滤（按主题筛选）

**写入触发**：
- L1 的记录被提炼时 → 写入 L2
- 用户明确说"记住这个"→ 直接写入 L2
- 任务总结、技术笔记 → 直接写入 L2

### 3.4 L3 核心记忆（Core）

**存储格式**：单一 Markdown 文件 `MEMORY.md`

这是最精炼、最重要的信息，我每次启动都必须读取：

```markdown
# Claw 核心记忆

## 用户
- 欧阳，繁体中文，直接坦率

## 关键路径
- 桌面记忆: C:\Users\tivol\OneDrive\桌面\Desktop\Claw_Memory\
- ClawOS: C:\Users\tivol\OneDrive\桌面\ClawOS\

## 项目状态
- 阶段二进行中...

## 待办
- ...
```

**更新规则**：
- 只能在会话结束时更新（避免频繁写入噪音）
- 每次更新必须经过"这值得永远记住吗？"的检验
- 由 L2 中的高频访问条目自动提炼

---

## 4. Context Reset 机制

参考 Agent Harness 报告：上下文利用率 > 40% 会断崖式下跌。

### 4.1 Reset 策略

```python
class ContextResetManager:
    def __init__(self, threshold_high=0.40, threshold_critical=0.70):
        self.threshold_high = threshold_high
        self.threshold_critical = threshold_critical

    def evaluate_and_reset(self, context: ConversationContext) -> ResetAction:
        utilization = context.token_count / context.max_tokens

        if utilization < self.threshold_high:
            return ResetAction.NONE

        if utilization < self.threshold_critical:
            # 生成摘要，保留关键信息，清除冗余
            summary = self._generate_summary(context)
            self._flush_to_l1(context.recent_turns)
            return ResetAction.SOFT_RESET(summary=summary)

        # 紧急：只保留当前任务状态
        task_state = self._extract_task_state(context)
        return ResetAction.HARD_RESET(task_state=task_state)
```

### 4.2 保留什么

| Reset 类型 | 保留 | 清除 |
|-----------|------|------|
| SOFT | 当前任务上下文 + 最近 5 轮对话 | 早期对话细节 |
| HARD | 仅当前任务的目标和状态 | 几乎所有对话历史 |

---

## 5. 记忆写入协议

### 5.1 什么时候记

```
触发条件                    → 写入层级    → 格式
─────────────────────────────────────────────────
用户说了重要的事             → L2           → 知识条目
任务完成                    → L1           → 事件记录
犯了错误并学到教训          → L2           → 经验条目
发现了新的信息/知识         → L2           → 知识条目
用户说"记住这个"            → L3           → 核心条目
上下文快满了                → L0→L1        → 压缩迁移
L1 条目超过 7 天且重要      → L2           → 提炼迁移
L2 高频条目                 → L3           → 提炼迁移
会话结束                    → L3           → 更新核心记忆
```

### 5.2 重要性判断

```python
def should_remember(self, event: Event) -> RememberDecision:
    """判断事件是否值得记住"""
    score = 0.0

    # 用户相关
    if event.involves_user_preference:
        score += 0.4
    if event.involves_user_instruction:
        score += 0.3
    if event.involves_user_correction:
        score += 0.5  # 纠正最值得记

    # 任务相关
    if event.is_task_completion:
        score += 0.3
    if event.is_error_with_lesson:
        score += 0.4

    # 知识相关
    if event.contains_new_knowledge:
        score += 0.3

    # 去重检查
    if self.already_knows(event.key_insight):
        score -= 0.3

    return RememberDecision(
        remember=score >= 0.3,
        level="L2" if score >= 0.6 else "L1",
        importance=min(score, 1.0)
    )
```

---

## 6. 忘记协议

遗忘不是被动发生，而是主动管理。

```python
class ForgettingProtocol:
    def daily_cleanup(self):
        """每日执行"""
        # 1. 清理 L1 中超过 7 天且重要性低的记录
        self._expire_l1_records(max_age_days=7, min_importance=0.5)

        # 2. 提炼 L1 中超过 7 天且重要性高的记录到 L2
        self._promote_to_l2(max_age_days=7, min_importance=0.5)

        # 3. 清理 L2 中从未被检索过的条目（30天）
        self._expire_orphan_l2_records(max_age_days=30, min_access_count=0)

        # 4. 精简 L3（保持在 100 条以内）
        self._consolidate_core_memory(max_items=100)
```

---

## 7. 实现

### 文件结构

```
core/
  memory.py           # MemoryManager（整合四层记忆）
  memory_l0.py        # WorkingMemoryMonitor
  memory_l1.py        # EpisodicMemory
  memory_l2.py        # SemanticMemory
  memory_l3.py        # CoreMemory
  context_reset.py    # ContextResetManager
  forgetting.py       # ForgettingProtocol
```

### MemoryManager 接口

```python
class MemoryManager:
    """四层记忆的统一入口"""

    def remember(self, event: Event) -> None:
        """记住一件事"""

    def recall(self, query: str, level: str = "auto") -> List[MemoryItem]:
        """回忆相关的事"""

    def forget(self, criteria: ForgettingCriteria) -> int:
        """主动遗忘"""

    def consolidate(self) -> ConsolidationReport:
        """整理记忆（提炼、迁移、清理）"""

    def get_context_summary(self) -> str:
        """获取当前上下文摘要（供 LLM 使用）"""

    def status(self) -> MemoryStatus:
        """记忆系统健康状态"""
```

---

*记忆协议完成。接下来是 Decision Loop —— 我怎么做决定。*
