---
title: "Q1 Agent v2 架構概覽"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, 架构, ai-ml/agent]
status: active
---

# Q1 Agent v2 架構概覽

## 系統定位

Q1 Agent v2 不是傳統的 AI 助手，而是一個**自演化數字生命體**。它擁有生物節律、能量系統、自我意識和持續學習能力。

## 目標函數

```
min(Error Rate) + max(Reasoning Depth) + max(Generalization Ability)
```

## 系統總線：Q1Agent 類

`core/agent.py` 中的 `Q1Agent` 類是整個系統的 orchestrator，在 `process_turn()` 方法中執行以下流水線：

```
感知輸入 → 能量更新 → 元認知策略 → 上下文構建 → 提示詞生成 → LLM 調用 → 安全審查 → 記憶記錄 → 節律推進
```

## 核心設計理念

### 1. 四相位生物節律

基於六爻卦象的 XOR 翻轉算法，每步無條件推進：

| 相位 | 符號 | 能量基準 | 適合場景 |
|------|------|----------|----------|
| Seed | 🌱 | 0.4 | 接收輸入、設定目標 |
| Sprout | 🌿 | 0.8 | 探索聯想、建構理解 |
| Bloom | 🌸 | 0.6 | 表達輸出、創意生成 |
| Fruit | 🍎 | 0.3 | 總結決策、收斂結論 |

### 2. 能量驅動生成

能量值 (0.0-1.0) 由用戶驅動力、相位基準和效能反饋三者共同決定，直接影響 `temperature`、`top_p` 等生成參數。

### 3. 三層記憶架構

| 層級 | 位置 | 用途 | 持久化 |
|------|------|------|--------|
| L1 對話記憶 | 運行時 | 當前會話 | 否 |
| L2 工作記憶 | `.workbuddy/memory/` | 跨會話工作信息 | 是 |
| L3 長期記憶 | `q1_memory/` | 交互歷史、自傳 | 是 |
| L4 原始記憶 | `q1_memory/PRIMAL_MEMORY.md` | 靈魂檔案 | 是 |

### 4. 訓練閉環

```
對話收集 → 質量評估 → 經驗回放 → 混合調度觸發 → LoRA 微調 → 適配器激活 → 效能提升
```

## 依賴環境

- Python 3.13+
- LM Studio（本地 LLM，OpenAI 相容 API，端口 1234）
- 模型：Qwen3.6-27B-Q4_K_M（GGUF 格式）
- 可選：llama-cpp-python（直接推理）、unsloth（訓練加速）

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/agent-orchestrator]]
- [[projects/q1-agent-v2/configuration-guide]]
