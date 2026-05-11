---
title: "韌性引擎"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# 韌性引擎

> 文件：`core/resilience.py` | 比喻：自癒機制 | v1.0.0 (Author: Claw)

## 概述

讓 Q1 具備「試錯 → 分析 → 修正 → 再嘗試」的自主能力。當工具執行失敗時，韌性引擎負責錯誤分類、自動修正和策略回報。

## 錯誤分類 (ErrorCategory)

| 類別 | 正則模式 | 自動修正策略 |
|------|----------|------------|
| FILE_NOT_FOUND | `no such file`, `找不到.*文件` | 同目錄查找相似文件 |
| PATH_INVALID | `invalid path`, `路徑無效` | 轉為絕對路徑 |
| NETWORK_TIMEOUT | `timeout`, `超時` | 縮減請求範圍 |
| PARAM_MISSING | `missing.*required`, `缺少.*參數` | 默認值填充 |
| PERMISSION_DENIED | `permission denied`, `權限不足` | 需 LLM 決策 |
| COMMAND_FAILED | `command failed`, `命令失敗` | 需 LLM 決策 |

## RecoveryAction 數據類

```python
RecoveryAction(
    category: ErrorCategory,     # 錯誤分類
    original_call: Dict,          # 原始工具調用
    recovered_call: Optional[Dict], # 修正後的調用
    strategy: str,                # 修正策略描述
    confidence: float,            # 信心度 0-1
    requires_llm: bool            # 是否需要 LLM 決策
)
```

## 工作流程

```
工具失敗 → classify_error() → attempt_recovery()
    ↓                          ↓
    確定錯誤類別            針對性自動修正
    ↓                          ↓
    無法自動修正          format_recovery_hint()
    ↓                          ↓
    requires_llm=True      交給 LLM 重新決策
```

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/toolbox]]
- [[projects/q1-agent-v2/agent-orchestrator]]
