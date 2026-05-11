---
title: "感知輸入模組"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 感知輸入模組

> 文件：`core/perception.py` | 比喻：感官系統 | v2.0.0

## 概述

負責處理和解析用戶輸入，提取有意義的特徵，為後續處理提供統一視圖。

## 感知結果 (PerceptionResult)

| 欄位 | 說明 | 類型 |
|------|------|------|
| content | 原始輸入 | str |
| user_drive | 用戶驅動力 | float |
| sentiment | 情感分數 (-1~1) | float |
| urgency | 緊急程度 (0~1) | float |
| complexity | 複雜度等級 | str |
| has_question | 是否包含問題 | bool |
| language_hint | 語言提示 (zh-TW/zh-CN/en) | str |
| word_count | 字數 | int |
| rhythm_phase | 感知時的相位 | str |

## 特徵提取流程

```python
perceive(raw_input):
    1. user_drive = compute_user_drive(raw_input)    # 複雜度 → 驅動力
    2. sentiment = analyze_sentiment(raw_input)        # 關鍵詞 → 情感
    3. urgency = compute_urgency(raw_input)            # 關鍵詞 → 緊急度
    4. complexity = compute_complexity(raw_input)      # 技術詞密度 → 等級
    5. has_question = _detect_question(raw_input)       # 正則 → 問題檢測
    6. language_hint = _detect_language(raw_input)      # 關鍵詞 → 語言
```

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/energy-system]]
- [[projects/q1-agent-v2/architecture-overview]]
