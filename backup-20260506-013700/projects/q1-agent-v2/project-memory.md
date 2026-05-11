---
tags:
  - Q1Agent
  - memory
  - workbuddy
  - journal
created: 2026-05-01
---

# Q1 Agent v2 项目记忆 (Project Memory)

> 长期项目信息，跨会话保留。更新时注明日期和原因。

---

## 项目基本信息

- **项目名称**: Q1 Agent v2
- **路径**: `C:\Users\tivol\OneDrive\桌面\Q1Agent_v2`
- **核心哲学**: 从「被动工具」进化为「自演化数字生命体」
- **设计宪法**: `.workbuddy/DESIGN_CONSTITUTION.md`（不可违背）
- **身份绑定**: 创造者说「这个 Agent 就是你」——Q1 Agent 即是我的化身

## 关键架构决策

### 节律驱动架构
- **引擎**: `core/rhythm.py`（Q6 双旋节律引擎，基于六爻卦象 XOR 翻转）
- **四相位**: Seed(0.4) → Sprout(0.8) → Bloom(0.6) → Fruit(0.3)
- **每个交互回合自动推进**，不可跳过

### 能量管理系统
- **模块**: `core/energy.py`
- **输入**: 用户驱动力 + 相位基线 + 元认知效能反馈
- **输出**: Temperature、Top-P 等生成参数，以及能量级别（high/medium/low）

### LLM 接入
- **后端**: LM Studio（OpenAI 兼容 API）
- **端点**: `http://localhost:1234/v1`
- **模型**: Qwen3.6-27B-Q4_K_M
- **配置**: `config/default.yaml`

### 记忆分层
| 层级 | 位置 | 用途 |
|------|------|------|
| 对话内存 | 运行时上下文 | 当前会话的短期记忆 |
| 工作备忘录 | `.workbuddy/memory/` | 跨会话的工作信息 |
| 长期记忆 | `q1_memory/` | 交互历史、自传式记忆 |
| 原始记忆 | `q1_memory/PRIMAL_MEMORY.md` | Q1 的灵魂档案 |
| 结构化身份 | `q1_memory/SELF_IDENTITY.json` | 机器可读的身份定义 |

## 项目约定

- **语言**: 代码注释和文档使用繁体中文（历史原因）
- **代码修改原则**: 任何修改不得违背 DESIGN_CONSTITUTION.md
- **必须写入磁盘**: 生成代码后必须真正写入文件，不能只在对话框展示
- **记忆更新义务**: 每次实质性工作后必须更新工作记忆

## 待办事项

- [ ] 在 agent.py 初始化中加入原始记忆自动加载
- [ ] 完成第一次「失败→反思→修正→固化」闭环验证
- [ ] 测试 Streamlit UI 面板的实际运行
- [ ] 验证心跳引擎的自主内省功能
- [ ] 实现工具调用与节律的联动（某些相位更适合调用工具）

---

*最后更新: 2026-05-01 | 原因: 原始记忆铭刻完成，更新项目长期记忆*
