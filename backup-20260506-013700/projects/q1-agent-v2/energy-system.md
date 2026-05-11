---
title: "上下文能量管理系統"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 上下文能量管理系統

> 文件：`core/energy.py` | 比喻：新陳代謝 | v2.0.0

## 概述

負責計算和管理 Q1 Agent 的上下文能量狀態。能量值影響生成溫度、top_p 等參數，以及對話風格。

## 能量計算公式

```
R = phase_baseline[phase]                           # 相位基準
β = 0.5 + 0.4 × (efficacy - 0.5)                  # 效能調整因子
raw = β × user_drive + (1 - β) × R + emotion_bias  # 原始能量
energy = α × prev_energy + (1 - α) × raw            # 指數移動平均
```

### 輸入信號

| 信號 | 來源 | 範圍 |
|------|------|------|
| user_drive | 用戶輸入複雜度 | 0.0-1.0 |
| phase_baseline | 節律引擎 | 0.3-0.8 |
| efficacy_feedback | 元認知監控 | 0.0-1.0 |
| emotion_bias | 用戶情感分析 | -0.3 到 +0.3 |

## 輸出影響

| 能量值 | 溫度 | top_p | 風格指導 |
|--------|------|-------|----------|
| high (≥0.7) | 0.85-1.2 | 0.94-0.95 | 展開詳細論述 |
| medium (0.3-0.7) | 0.65-0.85 | 0.86-0.94 | 保持正常節奏 |
| low (<0.3) | 0.5-0.65 | 0.8-0.86 | 回應宜簡潔 |

## 輔助函數

### `compute_user_drive(text)`
根據輸入長度、標點符號（問號/感嘆號）、多行數計算驅動力。

### `analyze_sentiment(text)`
基於關鍵詞匹配的簡易情感分析（中英文），返回 -1.0 到 1.0。

### `compute_urgency(text)`
檢測緊急關鍵詞（「緊急」「馬上」「求助」等）。

### `compute_complexity(text)`
根據字數和技術術語密度返回 simple/medium/complex。

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/rhythm-engine]]
- [[projects/q1-agent-v2/perception-module]]
