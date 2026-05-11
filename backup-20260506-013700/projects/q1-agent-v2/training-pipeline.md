---
tags:
  - Q1Agent
  - module
  - prompt
  - template
  - jinja2
created: 2026-05-05
aliases:
  - 訓練管線
  - Training Pipeline
---

# 訓練管線總覽 (Training Pipeline Overview)

> **源碼**: `core/training/` 目錄（5 個模組）
> **生命隱喻**: 神經可塑性 — 從經驗中重塑行為模式
> **觸發**: [[hybrid-scheduler|混合調度器]] 自動 / 手動

---

## 概述

Q1 的訓練管線是一套完整的自我進化系統，從對話數據採集到 LoRA 微調再到適配器管理，形成閉環的自我改進鏈。

---

## 管線架構

```
對話交互
    ↓
┌─────────────────────┐
│  TrainingDataCollector  │  ← 質量評估 + 樣本採集
│  (data-collector)    │
└─────────┬───────────┘
          ↓ 高質量樣本
┌─────────────────────┐
│  ReplayBuffer       │  ← 優先級抽樣 + 災難性遺忘防護
│  (experience-replay) │
└─────────┬───────────┘
          ↓ 批次採樣
┌─────────────────────┐
│  HybridLearningScheduler │  ← 多觸發條件調度
│  (hybrid-scheduler)  │
└─────────┬───────────┘
          ↓ 觸發訓練
┌─────────────────────┐
│  AgentSelfTrainer   │  ← unsloth / PEFT 雙後端
│  (lora-trainer)     │
└─────────┬───────────┘
          ↓ 新適配器
┌─────────────────────┐
│  AdapterManager     │  ← 適配器註冊/激活/版本管理
│  (adapter-manager)  │
└─────────────────────┘
```

---

## 元學習層

在管線之上，還有 [[meta-learner|元學習器 V4]] 提供高層次的學習價值函數：

```
MetaLearnerV4
├── TD(λ) 價值函數（在線學習）
├── 吸引子狀態（4 相位）
└── 元獎勵計算（內在 + 外在 + 好奇心）
```

---

## 模組索引

| 模組 | 筆記 | 職責 |
|------|------|------|
| `collector.py` | [[data-collector]] | 對話質量評估 + 高質量樣本採集 |
| `replay.py` | [[experience-replay]] | 優先級經驗回放緩衝區 |
| `meta_learner_v4.py` | [[meta-learner]] | TD(λ) 元學習 + 吸引子 |
| `hybrid_scheduler.py` | [[hybrid-scheduler]] | 多條件訓練觸發調度 |
| `trainer.py` | [[lora-trainer]] | LoRA 微調執行 |
| `adapter_manager.py` | 適配器版本管理 | 適配器註冊/激活/切換 |

---

## 數據流

1. 每次對話結束 → Collector 評估質量 → 質量 ≥ 0.6 的入緩衝區
2. 緩衝區達閾值 / 共振檢測 / 效能下降 → Scheduler 觸發訓練
3. Trainer 從 Collector 取樣本 → 準備 JSONL → 執行 LoRA 微調
4. 新適配器 → AdapterManager 註冊並激活
5. MetaLearner 在線更新價值函數，影響未來調度決策

---

## 訓練配置

預設參數（`TrainingConfig`）:

| 參數 | 預設值 |
|------|--------|
| `lora_rank` | 8 |
| `lora_alpha` | 16 |
| `lora_dropout` | 0.05 |
| `batch_size` | 4 |
| `learning_rate` | 3e-4 |
| `num_epochs` | 3 |
| `max_seq_length` | 512 |
| `gradient_accumulation_steps` | 4 |
