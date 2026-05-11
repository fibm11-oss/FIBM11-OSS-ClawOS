---
tags:
  - Q1Agent
  - module
  - training
  - lora
  - fine-tuning
created: 2026-05-05
aliases:
  - LoRA 訓練器
  - Trainer
---

# LoRA 訓練器 (LoRA Trainer)

> **源碼**: `core/training/trainer.py` (~385 行)
> **生命隱喻**: 突觸強化 — 通過微調加強有用連接
> **上游**: [[hybrid-scheduler|調度器]]、[[data-collector|數據收集器]]
> **下游**: [[training-pipeline|AdapterManager]]

---

## 概述

`AgentSelfTrainer` 執行 LoRA（Low-Rank Adaptation）微調訓練。支持 unsloth（高性能加速）和標準 PEFT 兩種後端，自動降級。每次訓練產生一個帶時間戳的 run 目錄和檢查點。

---

## 訓練配置

```python
@dataclass
class TrainingConfig:
    model_name: str = "meta-llama/Llama-2-7b-chat-hf"
    lora_rank: int = 8
    lora_alpha: int = 16
    lora_dropout: float = 0.05
    batch_size: int = 4
    learning_rate: float = 3e-4
    num_epochs: int = 3
    max_seq_length: int = 512
    warmup_steps: int = 100
    save_steps: int = 500
    logging_steps: int = 50
    gradient_accumulation_steps: int = 4
```

---

## 雙後端架構

```
train(data_path, trigger_type)
        ↓
   use_unsloth?
    ├── YES → _train_with_unsloth()   ← 優先
    │           ↓ ImportError
    │         _train_with_peft()      ← 降級
    └── NO  → _train_with_peft()      ← 直接
```

### unsloth 後端

- `FastLanguageModel.from_pretrained()` 加載模型（4-bit 量化）
- `FastLanguageModel.get_peft_model()` 添加 LoRA 適配器
- 目標模塊: `q_proj`, `k_proj`, `v_proj`, `o_proj`
- 自動檢測 bf16 支持
- 使用 `gradient_checkpointing="unsloth"` 節省顯存

### PEFT 後端

- 生成配置 JSON
- 創建佔位符適配器目錄
- 實際訓練需外部腳本補充

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `train(data_path, trigger_type)` | 主訓練入口 |
| `_prepare_data(data_path, run_dir)` | JSONL → ChatML 格式轉換 |
| `_format_conversation(messages)` | 對話轉訓練文本 |
| `_train_with_unsloth()` | unsloth 高性能訓練 |
| `_train_with_peft()` | PEFT 標準訓練 |
| `get_training_history()` | 訓練歷史列表 |
| `get_latest_checkpoint()` | 最新檢查點路徑 |
| `cleanup_old_checkpoints(n)` | 清理舊檢查點（保留最近 n 個） |

---

## 輸出結構

```
q1_memory/training/adapters/
└── run_<timestamp>/
    ├── train.jsonl           # 處理後的訓練數據
    ├── final_adapter/        # LoRA 適配器檢查點
    └── training_config.json  # 運行配置快照
```

---

## 設計亮點

1. **自動降級**: unsloth 不可用時自動切換到 PEFT
2. **Run 隔離**: 每次訓練獨立目錄，帶時間戳 ID
3. **清理機制**: `cleanup_old_checkpoints()` 防止磁盤空間耗盡
4. **可追溯**: 每次運行保存完整配置快照
