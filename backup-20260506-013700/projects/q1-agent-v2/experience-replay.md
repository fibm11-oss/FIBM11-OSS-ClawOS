---
tags:
  - Q1Agent
  - module
  - training
  - replay
  - buffer
created: 2026-05-05
aliases:
  - 經驗回放
  - Replay Buffer
---

# 經驗回放緩衝區 (Experience Replay Buffer)

> **源碼**: `core/training/replay.py` (~331 行)
> **生命隱喻**: 夢境鞏固 — 在「睡眠」中重溫關鍵經驗
> **上游**: [[data-collector|數據收集器]]、[[meta-learner|元學習器]]
> **下游**: [[hybrid-scheduler|調度器]]

---

## 概述

`ReplayBuffer` 實現優先級經驗回放機制，防止災難性遺忘。高價值經驗更頻繁地被回放，低價值經驗較少重溫，同時通過重要性採樣權重校正偏見。

---

## 核心機制

### 優先級抽樣

```
priority_i^α
P(i) = ─────────
  Σ p_j^α
```

- `α = 0.6`: 控制優先級影響力（0 = 均勻，1 = 完全按優先級）
- 高優先級樣本更可能被選中
- 使用 numpy 進行高效採樣

### 重要性採樣權重

```
w_i = (N × P(i))^(-β)
```

- `β = 0.4`: 控制偏差校正程度
- 正規化到 [0, 1] 範圍
- 用於加權損失函數，校正優先級抽樣帶來的分布偏移

---

## ExperienceSample 數據類

```python
@dataclass
class ExperienceSample:
    state: Dict           # 狀態表示（含相位、能量等）
    action: str           # 執行的動作
    reward: float         # 獲得的獎勵
    next_state: Optional  # 下一狀態
    done: bool            # 是否終止
    priority: float       # 優先級（影響採樣概率）
    timestamp: float      # 時間戳
```

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `add(sample)` | 添加經驗樣本 |
| `sample(batch_size)` | 優先級採樣一批樣本 |
| `sample_by_phase(phase, n)` | 按相位採樣（確保多樣性） |
| `update_priorities(indices, priorities)` | 更新採樣後的優先級（TD 誤差） |
| `compute_is_weights(indices, priority)` | 計算重要性採樣權重 |
| `get_recent_samples(n, phase)` | 獲取最近樣本 |
| `save()` / `_load()` | 持久化 / 恢復 |
| `get_statistics()` | 統計（含相位分佈） |

---

## 配置參數

| 參數 | 預設值 | 說明 |
|------|--------|------|
| `capacity` | 10000 | 緩衝區容量 |
| `alpha` | 0.6 | 優先級指數 |
| `beta` | 0.4 | 重要性採樣指數 |

---

## 設計亮點

1. **反災難性遺忘**: 舊經驗不會被新數據完全覆蓋
2. **相位感知採樣**: `sample_by_phase()` 確保訓練數據的相位多樣性
3. **雙存儲**: deque 內存 + JSON 磁盤持久化
4. **統計透明**: 提供完整的統計接口（容量、利用率、相位分佈、平均優先級）
