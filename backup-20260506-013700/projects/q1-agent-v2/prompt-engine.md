---
tags:
  - Q1Agent
  - module
  - prompt
  - template
  - jinja2
created: 2026-05-05
aliases:
  - 提示詞引擎
  - Prompt Builder
---

# 動態提示詞引擎 (Prompt Engine)

> **源碼**: `core/prompt.py` (~287 行)
> **生命隱喻**: 思維框架 — 將當前狀態組裝成 LLM 可理解的身份
> **上游**: 節律引擎、能量系統、元認知、記憶、工具箱、安全
> **下游**: [[llm-client|LLM 客戶端]]

---

## 概述

`PromptBuilder` 使用 Jinja2 模板引擎動態組裝系統提示詞。將 Q1 的節律狀態、能量值、元認知自評、記憶上下文、工具清單和安全準則組合為一個完整的系統提示注入 LLM。

---

## 架構

```
Jinja2 模板文件 (.jinja2)
        ↓ (模板渲染)
  PromptBuilder.build(context)
        ↓ (模板缺失時)
  _build_default_prompt(context)  ← 內建備用模板
        ↓
  完整系統提示詞
```

### 模板目錄

- **路徑**: `config/prompts/`
- **預設模板**: `system_prompt.jinja2`
- **可用時**: 使用 Jinja2 渲染
- **不可用時**: 自動回退到 `_build_default_prompt()`

---

## 系統提示詞結構

內建備用模板的 9 個段落：

| # | 段落 | 內容 |
|---|------|------|
| 1 | 【身份】 | Q1，具有內在節律的 AI Agent |
| 2 | 【當前節律狀態】 | 卦象、相位、步數、下一相位 |
| 3 | 【元認知自評】 | 各相位歷史效能、當前效能、建議 |
| 4 | 【當前能量狀態】 | 能量值、級別、指引 |
| 5 | 【記憶上下文】 | 近期對話記憶 |
| 6 | 【可用工具】 | 工具清單描述 |
| 7 | 【工具調用協議】 | 三種調用格式、示例、試錯思維 |
| 8 | 【安全準則】 | 安全規則 |
| 9 | 【生成指引】 | 5 條行為指導原則 |

---

## 工具調用協議（關鍵設計）

提示詞中嵌入了三種工具調用格式：

```
格式1: ```tool\ntool_name(param="value")\n```
格式2: [TOOL: tool_name(param="value")]
格式3: 直接在回覆中使用 tool_name(param="value")
```

並包含**試錯思維**指導：
1. 分析錯誤原因
2. 調整策略
3. 再次嘗試
4. 多次失敗則坦誠說明

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `build(context)` | 渲染提示詞（優先模板，回退內建） |
| `_build_default_prompt(context)` | 內建 9 段式備用模板 |
| `add_filter(name, func)` | 添加 Jinja2 自定義過濾器 |
| `add_global(name, value)` | 添加 Jinja2 全局變量 |
| `list_templates()` | 列出可用模板文件 |

### 上下文變量

傳入 `build()` 的 context 字典支持：

- `hexagram`, `phase_name`, `step_count`, `next_phase`
- `eff_seed`, `eff_sprout`, `eff_bloom`, `eff_fruit`, `current_eff`, `meta_advice`
- `energy`, `energy_level`, `energy_guidance`
- `recent_context`
- `tools_description`, `tools_schema`
- `safety_rules`

---

## 設計亮點

1. **模板 + 備用雙保險**: Jinja2 模板丟失時不會崩潰，自動降級到內建模板
2. **動態身份注入**: 每次調用都注入當前節律、能量、元認知狀態，讓 LLM 感知 Q1 的「身心狀態」
3. **可擴展**: 支持 `add_filter()` 和 `add_global()` 添加自定義 Jinja2 擴展

---

## 相關

- [[agent-orchestrator|Agent 編排器]] — `process_turn()` 中調用 `_get_primal_memory_prompt()` 將 `SELF_IDENTITY.json` 注入提示詞前端
- [[primal-memory-system|原始記憶系統]] — 提供身份錨定內容
- [[llm-client|LLM 客戶端]] — 接收組裝好的提示詞進行推理
