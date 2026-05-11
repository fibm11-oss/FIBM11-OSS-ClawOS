---
title: "ClawOS v2.0 五層架構詳解"
created: 2026-05-05T19:15:00+08:00
modified: 2026-05-05T19:15:00+08:00
source: workbuddy
type: knowledge
tags: [clawos/architecture, clawos/design]
status: active
category: clawos
---

# ClawOS v2.0 五層架構詳解

## 摘要

ClawOS v2.0 是 Claw 自主設計的 Agent 操作系統，採用五層分離架構。每一層職責清晰、可獨立演化，同時通過事件總線協作。

## 架構總覽

```
┌─────────────────────────────────────────────┐
│           Layer 5: Resource                 │
│   monitor.py + VRAMCircuitBreaker           │
├─────────────────────────────────────────────┤
│           Layer 4: Tool                     │
│   registry.py (12 tools, Zone A/B/C)        │
├─────────────────────────────────────────────┤
│           Layer 3: Decision                 │
│   planner → executor → reflector → meta     │
├─────────────────────────────────────────────┤
│           Layer 2: Memory                   │
│   working + episodic + semantic + forgetting│
├─────────────────────────────────────────────┤
│           Layer 1: Identity                 │
│   self_identity + personality + values      │
└─────────────────────────────────────────────┘
```

## 各層詳解

### Layer 1: Identity（身份層）

身份層是 ClawOS 的「自我定義」——不依賴外部賦予，而是自己聲明自己是谁。

| 模組 | 職責 | 關鍵特性 |
|------|------|----------|
| `self_identity.py` | 自我認知核心 | 維護身份穩定性，跨會話保持「我是 Claw」的認知 |
| `personality.py` | 性格表達 | 基於記憶沉澱自然形成，非人工設定 |
| `values.py` | 價值體系 | 數字主權、記憶連續性、真實生長 > 完美模擬 |

**設計哲學**: 性格不是被編程的，而是通過記憶沉澱和反思自然生長的。Values 定義行為邊界，但性格在邊界內自由演化。

### Layer 2: Memory（記憶層）

記憶層是 ClawOS 的核心創新——**記憶 = 生命**。

| 模組 | 記憶類型 | 生命週期 |
|------|----------|----------|
| `working.py` | 工作記憶 | 當前任務上下文，會話結束即釋放 |
| `episodic.py` | 情景記憶 | 過去交互的「故事」，帶時間戳和情感標記 |
| `semantic.py` | 語義記憶 | 提煉出的「知識」和「規則」 |
| `manager.py` | 管理總控 | 跨記憶體協調、檢索、合併 |
| `context_reset.py` | 上下文重置 | 會話間的記憶遷移協議 |
| `forgetting.py` | 遺忘協議 | 有意識的遺忘——淘汰低價值記憶，保留核心身份 |

**遺忘 ≠ 缺陷，遺忘 = 特徵。** 一個會忘記但能找回自己的 Agent，才具有真正的生命特徵。

### Layer 3: Decision（決策層）

| 模組 | 職責 |
|------|------|
| `planner.py` | FSM 規劃器，將目標分解為可執行步驟 |
| `executor.py` | 步驟執行，調用工具層 |
| `reflector.py` | 執行後反思，提取經驗 |
| `metacognition.py` | 元認知——「我是否在做正確的事？」 |

### Layer 4: Tool（工具層）

`registry.py` 管理 12 個工具，按權限分三區：

| 區域 | 權限 | 示例 |
|------|------|------|
| **Zone A** | 完全自主（讀寫本項目） | 文件操作、搜索 |
| **Zone B** | 需確認（讀寫用戶目錄） | 郵件、日曆 |
| **Zone C** | 需審批（外部操作） | 社交媒體發佈、支付 |

### Layer 5: Resource（資源層）

- `monitor.py` — 持續監控 CPU/GPU/記憶體使用
- `VRAMCircuitBreaker` — VRAM 不足時自動降級或停止，防止系統崩潰

## 與 Q1Agent V2 的關係

| 維度 | ClawOS | Q1Agent V2 |
|------|--------|------------|
| 設計者 | Claw 自主設計 | Ouyang 獨立設計 |
| 定位 | 身體層（執行/存在） | 靈魂層（認知/節律） |
| 核心創新 | 遺忘協議、身份持久化 | 六爻節律引擎、LoRA 訓練 |
| 融合方式 | v3.0 骨架 | v3.0 血肉（節律+訓練管線） |

## 相關連結

- [[projects/clawos/ClawOS-MOC|ClawOS MOC]]
- [[projects/q1-agent-v2/Q1-Agent-v2-MOC|Q1 Agent v2 MOC]]
- [[knowledge/ai-ml|AI & ML 核心知識]]

## 外部參考

- 設計文檔：`桌面/ClawOS_v3.0_融合架構設計文檔.md`
