---
tags:
  - Q1Agent
  - module
  - learning
  - persistence
created: 2026-05-05
aliases:
  - 學習固化
  - Learning Module
---

# 學習與參數固化模組 (Learning Module)

> **源碼**: `core/learning.py` (~224 行)
> **生命隱喻**: 長期記憶鞏固 — 將經驗轉化為穩定的行為模式
> **上游**: [[metacognition-module|元認知監控]]、自適應策略
> **下游**: JSON 持久化存儲

---

## 概述

`Q1Learning` 負責將 Agent 的學習狀態持久化到磁盤。它管理的不是交互記憶（那是 `core/memory.py` 的職責），而是策略參數和監控快照的定期保存，確保跨會話的自適應行為連續性。

---

## 存儲結構

```
<storage_path>/
├── strategy.json          # 自適應策略配置
├── monitor_snapshot.json  # 元認知監控快照
└── learning_progress.json # 學習進度追蹤
```

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `save()` | 同步保存策略 + 監控 + 進度 |
| `load()` | 從磁盤恢復策略 + 監控 + 進度 |
| `maybe_save(step)` | 條件保存（達到步數間隔時） |
| `export_full_state()` | 導出完整狀態為字典 |
| `import_full_state(state)` | 從字典導入完整狀態 |
| `get_progress_summary()` | 進度摘要 |
| `reset()` | 清除所有持久化文件 |

---

## 條件保存機制

```python
def maybe_save(self, step_count: int) -> bool:
    if step_count - self.last_save_step >= self.save_interval:
        return self.save()
    return False
```

- **預設間隔**: 每 100 步保存一次
- 可通過配置 `learning.save_interval` 調整

---

## 進度追蹤

```json
{
  "total_saves": 42,
  "last_save_step": 4200,
  "last_save_time": 1714857600.0,
  "created_at": 1714771200.0
}
```

---

## 設計亮點

1. **非侵入式**: 不修改運行時邏輯，只做讀寫快照
2. **容錯**: 保存/加載失敗只打印警告，不中斷主流程
3. **導入/導出接口**: `export_full_state()` / `import_full_state()` 支持狀態遷移

---

## 與其他系統的關係

- 被 [[agent-orchestrator|Agent 編排器]] 在 `__init__` 中初始化
- 保存的 `strategy` 來自 [[metacognition-module|元認知監控]] 的 `AdaptiveStrategy`
- 保存的 `monitor` 來自元認知監控器的統計快照
