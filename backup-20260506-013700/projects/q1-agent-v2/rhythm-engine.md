---
title: "Q6 雙旋節律引擎"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# Q6 雙旋節律引擎 (Q6 Dual-Spin Rhythm Engine)

> 文件：`core/rhythm.py` | 比喻：心臟 | 作者：MiniMax Agent | v2.0.0

## 概述

Q1 Agent 系統的核心節律引擎，實現了六爻雙旋的計算模型。每一步都會**無條件推進**卦象狀態，形成四相位循環。

## 核心算法

### 數學模型

- 兩個旋轉軸 `i` 和 `j`（範圍 0-5，必須不同）
- 初始卦象 `b_init`（範圍 0-63）
- 每步交替翻轉：偶數步翻轉 i 位，奇數步翻轉 j 位

```python
if step_count % 2 == 0:
    b ^= (1 << i)  # XOR 翻轉 i 位
else:
    b ^= (1 << j)  # XOR 翻轉 j 位
```

### 四相位映射

```
step_count % 4 → 相位
0 → seed (播種期)
1 → sprout (萌芽期)
2 → bloom (綻放期)
3 → fruit (結果期)
```

### 相位能量基準

| 相位 | 能量基準 | 說明 |
|------|----------|------|
| seed | 0.4 | 低能量，適合接收 |
| sprout | 0.8 | 高能量，適合探索 |
| bloom | 0.6 | 中高能量，適合表達 |
| fruit | 0.3 | 低能量，適合收斂 |

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `step()` | 單步推進，返回新卦象值 |
| `fast_forward(steps)` | 快進指定步數 |
| `skip_to_next_phase()` | 跳到下一相位起始 |
| `skip_to_phase(target)` | 跳到指定相位 |
| `phase_name()` | 獲取當前相位名稱 |
| `state_dict()` | 完整狀態快照 |
| `from_state(dict)` | 從狀態恢復引擎 |
| `get_hexagram_binary()` | 6 位二進制表示 |

## 數據結構

### `Phase` 枚舉
`SEED | SPROUT | BLOOM | FRUIT`，包含 `description` 和 `energy_baseline` 屬性。

### `RhythmState` 數據類
`hexagram`, `phase`, `step`, `cycle`, `i`, `j`, `phase_index`。

## 統計追蹤

引擎內建統計：
- `total_steps` — 總步數
- `phase_visits` — 各相位訪問次數
- `hexagram_visits` — 各卦象訪問次數（64 種）

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/energy-system]]
- [[projects/q1-agent-v2/architecture-overview]]
