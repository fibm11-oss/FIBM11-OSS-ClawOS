---
tags:
  - Q1Agent
  - module
  - training
  - scheduler
  - trigger
created: 2026-05-05
aliases:
  - 混合調度器
  - Hybrid Scheduler
---

# 混合學習調度器 (Hybrid Learning Scheduler)

> **源碼**: `core/training/hybrid_scheduler.py` (~466 行)
> **生命隱喻**: 生物時鐘 — 決定何時該「睡覺鞏固記憶」
> **上游**: [[data-collector|Collector]]、[[meta-learner|MetaLearner]]
> **下游**: [[lora-trainer|Trainer]]、AdapterManager

---

## 概述

`HybridLearningScheduler` 是訓練管線的決策大腦。它結合三種觸發條件（緩衝區滿 / 共振檢測 / 效能下降）和兩種輔助觸發（手動 / 定時），在後台線程中持續監控並自動觸發訓練。

---

## 五種觸發類型

| 類型 | 枚舉 | 條件 | 置信度 |
|------|------|------|--------|
| 緩衝區滿 | `BUFFER_FULL` | 緩衝區大小 ≥ 閾值 | 1.0 |
| 共振檢測 | `RESONANCE` | 高質量樣本比例 ≥ 50% 或連續 ≥ 3 | 實際比例 |
| 效能下降 | `DEFICIT` | 效能下降 ≥ 閾值 | 下降量/閾值 |
| 手動 | `MANUAL` | 用戶觸發 | 1.0 |
| 定時 | `SCHEDULED` | 固定間隔 | 0.5 |

---

## 觸發條件詳解

### 緩衝區觸發
```
buffer_size >= buffer_threshold (預設 100)
```
最簡單的觸發：收集了足夠多的樣本。

### 共振觸發
```
high_quality_ratio >= 0.5  OR  consecutive_high >= 3
（閾值: resonance_threshold = 0.85）
```
檢測到「對話流進入最佳狀態」—— 這是訓練的最佳時機。

### 效能下降觸發
```
last_training_efficacy - current_avg >= deficit_threshold (預設 0.2)
```
檢測到性能退化——需要重新訓練來恢復。

---

## 調度器架構

```
start() → 後台線程 _run_scheduler()
                ↓
          每 60 秒檢查一次
                ↓
          _check_triggers()
          ├── _check_buffer_trigger()
          ├── _check_resonance_trigger()
          └── _check_deficit_trigger()
                ↓
          _handle_trigger(event)
                ↓ (confidence >= 0.7)
          _start_training(event)
                ↓ 新線程
          _run_training(event)
                ↓
          導出樣本 → trainer.train() → adapter_manager.register/activate
```

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `start()` / `stop()` | 啟動/停止後台調度線程 |
| `trigger_manual_training(reason)` | 手動觸發訓練 |
| `schedule_training(interval)` | 設置定時訓練 |
| `update_efficacy(value)` | 更新效能追蹤 |
| `get_status()` | 調度器狀態 |
| `get_trigger_summary()` | 觸發歷史摘要 |

---

## 回調機制

| 回調 | 時機 |
|------|------|
| `on_trigger_callback` | 觸發事件發生 |
| `on_training_start_callback` | 訓練開始 |
| `on_training_end_callback` | 訓練結束（含失敗） |

---

## 線程安全

- 使用 `threading.Lock` 保護訓練觸發
- `_training_in_progress` 標誌防止並發訓練
- `_stop_event` 優雅停止

---

## 設計亮點

1. **多條件智能觸發**: 不只依賴樣本數量，還考慮數據質量和性能退化
2. **共振檢測**: 在對話進入「心流」狀態時捕捉最佳訓練時機
3. **非阻塞**: 所有訓練在新線程中執行，不影響主交互
4. **統計完整**: 記錄所有觸發類型和訓練成功/失敗次數
