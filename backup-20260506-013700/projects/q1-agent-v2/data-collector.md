---
tags:
  - Q1Agent
  - module
  - training
  - data
  - collector
created: 2026-05-05
aliases:
  - 數據收集器
  - Collector
---

# 訓練數據收集器 (Training Data Collector)

> **源碼**: `core/training/collector.py` (~449 行)
> **生命隱喻**: 感知過濾 — 只記住值得學習的經驗
> **上游**: 對話交互
> **下游**: [[experience-replay|經驗回放緩衝區]]

---

## 概述

`TrainingDataCollector` 從對話歷史中評估並採集高質量樣本，用於後續 LoRA 微調。採用五維加權質量評估系統，支持相位平衡和稀缺相位優先策略。

---

## 質量評估體系

### 五維加權模型

| 維度 | 權重 | 評估方法 |
|------|------|---------|
| `user_drive` | 0.25 | 用戶驅動力（直接使用感知模組輸出） |
| `sentiment` | 0.15 | 情感分數正規化到 [0,1] |
| `length_ratio` | 0.20 | 回覆/輸入長度比（理想 0.8-2.0） |
| `phase_balance` | 0.20 | 鼓勵四相位均勻分佈（方差越小越好） |
| `engagement` | 0.20 | 對話輪數（≥5輪=1.0, ≥3=0.8, ≥2=0.6） |

**綜合公式**: `score = Σ(weight_i × dimension_i)`，結果裁剪到 [0.0, 1.0]

### 長度比例評分

| 比例範圍 | 評分 |
|---------|------|
| 0.8 - 2.0 | 1.0（理想） |
| < 0.5 | 0.4 |
| 0.5 - 0.8 | 0.7 |
| 2.0 - 3.0 | 0.8 |
| > 3.0 | 0.6 |

---

## TrainingSample 數據類

```python
@dataclass
class TrainingSample:
    messages: List[Dict[str, str]]  # 對話歷史
    quality_score: float            # 質量評分 (0-1)
    collection_reason: str          # 收集原因
    phase: str                      # 當時相位
    user_drive: float
    sentiment: float
    timestamp: float
    metadata: Dict
```

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `evaluate_and_collect()` | 評估 + 採集（質量 ≥ 閾值才入庫） |
| `get_samples_for_training()` | 按質量排序取樣 |
| `export_training_data()` | 導出 JSONL / ChatML 格式 |
| `get_statistics()` | 收集器統計摘要 |
| `clear_buffer()` | 清空緩衝區 |

---

## 採集策略

- **最小質量閾值**: 0.6（可配置）
- **緩衝區上限**: 500 條（deque 自動淘汰）
- **稀缺相位優先**: 某相位樣本 < 20 時自動標記為「稀缺」
- **定期持久化**: 每 50 條新樣本自動保存到磁盤

---

## 收集原因自動生成

```
"高質量對話; 用戶積極參與; 正向情感; sprout相位稀缺"
```

根據質量分數、用戶驅動力、情感值和相位稀缺度自動組合。

---

## 設計亮點

1. **相位平衡機制**: 評估中包含相位均勻度，避免訓練數據偏科
2. **稀缺優先**: 低採集量相位自動提升採集優先級
3. **多格式導出**: 支持 JSONL 和 ChatML 兩種訓練格式
