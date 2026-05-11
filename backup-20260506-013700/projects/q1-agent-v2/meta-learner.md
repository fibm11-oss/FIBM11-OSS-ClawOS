---
tags:
  - Q1Agent
  - module
  - training
  - meta-learning
  - td-lambda
created: 2026-05-05
aliases:
  - 元學習器
  - Meta-Learner
---

# 元學習器 V4 (Meta-Learner V4)

> **源碼**: `core/training/meta_learner_v4.py` (~482 行)
> **版本**: 4.0.0
> **生命隱喻**: 學習如何學習 — 元層次的適應能力
> **上游**: [[experience-replay|經驗回放]]、[[data-collector|數據收集器]]
> **下游**: [[hybrid-scheduler|調度器]]（影響觸發決策）

---

## 概述

`MetaLearnerV4` 是 Q1 學習系統的高層次智能。它不直接修改模型權重，而是維護一個**價值函數**來評估每個狀態的「值得學習程度」，並通過 TD(λ) 算法在線更新。同時管理四個相位的**吸引子狀態**，模擬相位之間的引力關係。

---

## 核心數據結構

### ValueFunctionParams

```python
@dataclass
class ValueFunctionParams:
    theta: np.ndarray    # 權重向量（state_dim 維）
    bias: float          # 偏置項
    learning_rate: float = 0.01
    decay: float = 0.99  # 學習率衰減
```

### AttractorState

```python
@dataclass
class AttractorState:
    phase: str                    # 相位名稱
    center: np.ndarray            # 吸引子中心（單位圓上分佈）
    radius: float = 0.5           # 吸引子半徑
    strength: float = 1.0         # 吸引強度（隨激活次數衰減）
    activation_count: int = 0
```

### MetaReward

```python
@dataclass
class MetaReward:
    intrinsic: float    # 內在獎勵（價值估計增量）
    extrinsic: float    # 外在獎勵（outcome 評分）
    curiosity: float    # 好奇心獎勵（狀態新奇度）
    total: float        # 加權總獎勵
```

---

## TD(λ) 價值函數

### 線性價值函數

```
V(s) = θ · s + bias
```

- 狀態特徵向量 `s` 由 `compute_state_features()` 構造
- 估計值裁剪到 [0.0, 1.0]

### TD 更新

```
δ = target - V(s)                    # TD 誤差
e_t = γλ × e_{t-1} + s               # 資格跡更新
θ = θ + lr × δ × e_t                 # 權重更新
bias = bias + lr × δ                 # 偏置更新
```

- `γ = 0.95`: 折扣因子
- `λ = 0.8`: 資格跡衰減（平衡即時與延遲信號）

---

## 狀態特徵構造

`compute_state_features()` 產生的特徵向量結構：

| 位置 | 特徵 | 維度 |
|------|------|------|
| [0:4] | 相位 one-hot 編碼 | 4 |
| [4] | 能量值 | 1 |
| [5:9] | 四相位效能值 | 4 |
| [9] | 到吸引子中心的距離 | 1 |
| [10] | 吸引強度 | 1 |
| [11:] | 上下文嵌入（如有） | 可變 |

---

## 吸引子狀態

四個相位對應四個吸引子，均勻分佈在單位圓上：

```
      bloom (0, 1)
         ↑
seed (-1, 0) → (1, 0) sprout
         ↓
      fruit (0, -1)
```

- 初始強度 = 1.0
- 隨激活次數衰減: `strength = 1 / (1 + ln(1 + count))`
- 作用：讓元學習器理解不同相位對應的「理想」狀態空間位置

---

## 元獎勵計算

```
R_total = 0.3 × R_intrinsic + 0.5 × R_extrinsic + 0.2 × R_curiosity
```

| 組件 | 權重 | 計算方式 |
|------|------|---------|
| 內在 | 0.3 | 當前狀態的價值估計 `V(s)` |
| 外在 | 0.5 | 直接來自 outcome_score |
| 好奇心 | 0.2 | `min(‖s' - s‖ / 10, 0.3)` 狀態新奇度 |

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `compute_state_features()` | 構造狀態特徵向量 |
| `estimate_value(features)` | 估計狀態價值 |
| `compute_meta_reward()` | 計算三元獎勵 |
| `update_value_function()` | TD(λ) 更新 |
| `activate_attractor(phase)` | 激活相位吸引子 |
| `adjust_theta(delta, scale)` | 外部權重調整（LoRA 整合用） |
| `export_state()` / `import_state()` | 持久化 / 恢復 |

---

## 設計亮點

1. **「學習如何學習」**: 不直接調模型權重，而是評估什麼狀態值得學習
2. **三維獎勵**: 內在驅動 + 外在反饋 + 好奇心探索，平衡利用與探索
3. **吸引子引力**: 模擬相位之間的「引力場」，理解狀態空間結構
4. **資格跡**: λ 參數允許多步信號反傳，比純 TD(0) 更穩定
