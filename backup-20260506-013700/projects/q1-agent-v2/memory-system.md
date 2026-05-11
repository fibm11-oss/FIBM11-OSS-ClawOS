---
title: "記憶層架構"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 記憶層架構

> 文件：`core/memory.py` | 比喻：海馬體 | v2.0.0

## 概述

負責 Q1 Agent 的長期記憶和歷史交互存儲，實現交互歷史、自傳式記憶、元認知統計和反饋記錄的持久化。

## 存儲結構

```
q1_memory/{session_id}/
├── interactions.jsonl    — 交互歷史（追加寫入）
├── autobiography.jsonl   — 自傳式記憶（每 10 步寫入）
├── meta_stats.json       — 元認知統計快照
├── feedback.jsonl        — 用戶反饋記錄
└── learning_state.json   — 學習狀態
```

## 數據類型

| 類型 | 內容 |
|------|------|
| `InteractionRecord` | step_id, user_input, response, hexagram, phase, energy, efficacy_snapshot |
| `FeedbackRecord` | step_id, score, comment, feedback_type (explicit/implicit/tool) |
| `AutobiographyEntry` | step, hex, phase, efficacy, summary |

## 內存緩存

- 交互緩存：最近 100 條（deque）
- 自傳緩存：最近 50 條（deque）
- 統計緩存：整份載入

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `record_turn()` | 記錄一輪交互，自動更新統計 |
| `record_feedback()` | 記錄用戶反饋 |
| `search_interactions()` | 關鍵字搜索交互歷史 |
| `get_recent_context()` | 獲取最近 N 條上下文 |
| `get_avg_feedback_score()` | 平均反饋評分 |
| `clear_old_data()` | 清除指定步數前的舊數據 |
| `save_learning_state()` | 保存學習狀態 |
| `load_learning_state()` | 載入學習狀態 |

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/primal-memory-system]]
- [[projects/q1-agent-v2/architecture-overview]]
