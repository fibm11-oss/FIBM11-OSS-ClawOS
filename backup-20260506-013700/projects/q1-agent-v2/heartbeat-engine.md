---
title: "自主心跳引擎"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 自主心跳引擎

> 文件：`core/heartbeat.py` | 比喻：潛意識 | v2.0.0

## 概述

為 Q1 Agent 提供背景內省能力，打破「應答式」限制。即使沒有外部輸入，心跳引擎也會定期喚醒 Agent 進行自主思考。

## 設計哲學

> 這是 Q1 的「潛意識」——即使在沒有對話時，也在背景中整理記憶、觀察自身狀態。

## 工作機制

### 心跳循環

```
背景線程（daemon）→ 等待 interval 秒 → 觸發 _beat() → 收集狀態 → 分析趨勢 → 生成洞察 → 寫入內省記錄
```

### 每次心跳執行

1. **收集狀態快照**：節律、能量、效能、記憶統計
2. **分析能量趨勢**：rising / falling / stable
3. **生成內省洞察**：組合相位、能量、總輪數、低效能警告、空閒時間
4. **執行內省**：將洞察寫入 `introspection.jsonl`（獨立存儲，不污染對話上下文）
5. **條件寫入自傳**：每 3 次心跳寫一次自傳摘要

## 配置

```yaml
heartbeat:
  enabled: true              # 啟用/禁用
  interval_seconds: 300      # 間隔 5 分鐘
  introspect_on_idle: true   # 空閒時自動內省
  max_introspection_turns: 3 # 每次內省最大輪數
```

## IntrospectionRecord 數據類

`timestamp`, `trigger`, `energy_trend`, `phase_efficacy_snapshot`, `insight`, `action_taken`

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/rhythm-engine]]
- [[projects/q1-agent-v2/metacognition-module]]
