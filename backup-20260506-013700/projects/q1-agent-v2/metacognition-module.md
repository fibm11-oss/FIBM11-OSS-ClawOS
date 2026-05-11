---
title: "元認知監控系統"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 元認知監控系統

> 文件：`core/metacognition.py` | 比喻：前額葉皮層 | v2.0.0

## 概述

實現 Q1 Agent 的元認知能力——即「對自己思考過程的思考」。包括效能監控、策略調整和異常檢測。

## 核心功能

### 1. 效能監控

- 滑動窗口追蹤各相位成功率（窗口大小 200）
- 工具調用效能分相位統計
- 各工具的獨立效能追蹤

### 2. 異常檢測

- **不匹配檢測**: 當某相位效能 < 0.3 且另一 > 0.7 時觸發
- **趨勢檢測**: 分析相位效能的上升/下降/穩定趨勢
- **效能標準差**: 衡量效能穩定性

### 3. 自適應策略 (AdaptiveStrategy)

根據監控數據自動生成策略：
- `allow_fast_forward` — 是否允許自動快進低效相位
- `avoid_phase` — 應避免的相位
- `tool_defer_phases` — 工具調用應延遲的相位
- `tool_priority_phases` — 工具優先級映射

### 4. 回溯更新

`update_historical_score()` 支持根據用戶反饋回溯修改歷史記錄中的效能分數。

## 調整建議類型

| 類型 | 條件 | 建議 |
|------|------|------|
| fast_forward | 效能 < 0.2 | 快進到下一相位 |
| avoid_phase | 效能 < 0.3 | 減少關注 |
| tool_defer | 工具效能 < 0.3 | 延後工具操作 |

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/energy-system]]
- [[projects/q1-agent-v2/learning-module]]
