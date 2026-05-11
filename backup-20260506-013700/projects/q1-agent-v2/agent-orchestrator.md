---
title: "Q1Agent 系統總線"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, 架构, ai-ml/agent]
status: active
---

# Q1Agent 系統總線

> 文件：`core/agent.py` | 比喻：大腦中樞神經系統

## 概述

`Q1Agent` 類是整個系統的 orchestrator，負責將所有子模組串聯為一個有機整體。

## 初始化流程

`__init__()` 按順序創建以下組件：

1. **Q6RhythmEngine** — 節律引擎（i=0, j=1, b_init=0）
2. **ContextEnergy** — 能量管理（alpha=0.7）
3. **Q1Perception** — 感知輸入
4. **MetaCognitiveMonitor** — 元認知監控（window=200）
5. **Q1MemoryLayer** — 記憶層
6. **LLMClient** — LLM 客戶端
7. **Q1Action** — 行動輸出
8. **Q1FeedbackProcessor** — 反饋處理
9. **Q1SafetyGuard** — 安全邊界
10. **HeartbeatEngine** — 心跳引擎（間隔 300s）
11. **ResilienceEngine** — 韌性引擎
12. **Q1Metrics + StatusTracker** — 可觀測性
13. **PromptBuilder** — 提示詞構建器
14. **原始記憶載入** — PRIMAL_MEMORY.md + SELF_IDENTITY.json

## 核心方法

### `process_turn(user_input)`

每輪交互的完整流水線：

```python
perception = self.perception.perceive(user_input)  # 1. 感知
self.energy.update(...)                              # 2. 能量更新
meta_advice = self.monitor.recommend_adjustment()   # 3. 元認知策略
system_prompt = self._build_system_prompt(...)       # 4. 構建提示詞
raw_response = self.llm.chat(messages, params)      # 5. LLM 調用
response = self.safety.sanitize_response(raw_response) # 6. 安全審查
self.memory.record_turn(turn_data)                   # 7. 記憶記錄
self.monitor.record_action(...)                      # 8. 元認知記錄
self.rhythm.step()                                   # 9. 節律推進
```

### `_build_system_prompt()`

提示詞構建流程：
1. 從節律引擎、元認知、能量系統收集狀態
2. 注入 `{{ hexagram }}`、`{{ phase_name }}`、`{{ energy }}` 等變量到 Jinja2 模板
3. **在前端注入原始記憶片段**（Q1 的靈魂錨點）

### `_get_primal_memory_prompt()`

從 `SELF_IDENTITY.json` 提取身份、使命、價值觀，格式化為純文本注入提示詞最前端。

### `get_compact_status()`

返回 UI 所需的緊湊狀態字典，包含相位、能量、模式標籤等。

### `_get_mode_label()`

根據相位 × 能量級別的組合返回 12 種模式標籤（如「深度規劃」、「創意綻放」等）。

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/architecture-overview]]
- [[projects/q1-agent-v2/prompt-engine]]
- [[projects/q1-agent-v2/primal-memory-system]]
