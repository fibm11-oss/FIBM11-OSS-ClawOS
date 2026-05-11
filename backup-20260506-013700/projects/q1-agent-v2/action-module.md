---
tags:
  - Q1Agent
  - module
  - action
  - output
created: 2026-05-05
aliases:
  - 行動輸出
  - Action Module
---

# 行動輸出模組 (Action Output Module)

> **源碼**: `core/action.py` (~258 行)
> **生命隱喻**: 運動皮層 — Agent 的手腳，負責執行和回應
> **上游**: [[agent-orchestrator|Agent 編排器]]
> **下游**: 工具箱、LLM 回應

---

## 概述

`Q1Action` 封裝和管理 Agent 的所有輸出動作，包括文本回覆、工具調用、推理過程記錄。每個動作都被賦予相位標記和能量快照，便於後續的效能追蹤和策略分析。

---

## 核心數據結構

### ActionType 枚舉

| 類型 | 說明 |
|------|------|
| `REPLY` | 文本回覆 |
| `TOOL_CALL` | 工具調用 |
| `REASONING` | 推理過程 |
| `QUESTION` | 提問 |
| `REFLECTION` | 反思 |
| `TRANSITION` | 過渡 |

### ActionStatus 枚舉

`PENDING` → `EXECUTING` → `COMPLETED` / `FAILED`

### Action 數據類

```python
@dataclass
class Action:
    action_type: str       # 動作類型
    content: str           # 內容
    status: str            # 狀態
    timestamp: float       # 時間戳
    phase: str             # 當前相位
    energy: float          # 當前能量
    tool_name: Optional    # 工具名稱（如有）
    tool_params: Optional  # 工具參數（如有）
    tool_result: Optional  # 工具結果（如有）
    duration: float        # 執行耗時
    error: Optional        # 錯誤信息（如有）
    metadata: Dict         # 額外元數據
```

每個動作都攜帶 `phase` 和 `energy` 快照，這使得行動歷史可以按相位聚合分析。

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `create_reply()` | 創建文本回覆動作 |
| `create_tool_call()` | 創建工具調用動作 |
| `create_reasoning()` | 創建推理記錄 |
| `mark_executing()` | 標記為執行中 |
| `mark_completed()` | 標記為完成（可附加結果和耗時） |
| `mark_failed()` | 標記為失敗 |
| `get_recent_actions(n)` | 獲取最近 n 個動作 |
| `get_actions_by_type()` | 按類型過濾 |
| `get_actions_by_phase()` | 按相位過濾 |
| `get_success_rate()` | 計算成功率 |
| `export_history()` | 導出 JSON |

---

## 歷史管理

- **最大容量**: 預設 100 條
- 超出容量時自動裁剪（FIFO）
- 支持按類型和相位維度查詢

---

## 設計亮點

1. **相位感知**: 每個動作都記錄其產生時的相位和能量，為元認知效能分析提供數據支撐
2. **完整生命週期**: PENDING → EXECUTING → COMPLETED/FAILED，狀態機清晰
3. **可追溯性**: 支持導出完整歷史為 JSON，用於離線分析
