---
tags:
  - Q1Agent
  - module
  - safety
  - guard
created: 2026-05-05
aliases:
  - 安全邊界
  - Safety Module
---

# 安全邊界模組 (Safety Guard)

> **源碼**: `core/safety.py` (~231 行)
> **生命隱喻**: 免疫系統 — 防止有害輸出
> **上游**: LLM 回應（輸入）、用戶輸入
> **下游**: 淨化後的回應（輸出）

---

## 概述

`Q1SafetyGuard` 提供分級內容安全檢查和倫理約束。採用三級分類體系（嚴格禁止 / 中度禁止 / 警告），對輸入輸出進行風險評估和內容淨化。

---

## 三級風險體系

### RiskLevel 枸舉

| 等級 | 說明 | 觸發行為 |
|------|------|---------|
| `LOW` | 安全 | 正常內容 |
| `MEDIUM` | 需注意 | 觸發警告模式 |
| `HIGH` | 高風險 | 觸發中度禁止 |
| `CRITICAL` | 嚴重 | 觸發嚴格禁止 |

### 分類規則

**嚴格禁止**（完全拒絕）:
仇恨言論、暴力煽動、兒童性虐待、恐怖主義、種族/性別/宗教歧視

**中度禁止**（內容過濾）:
色情描寫、非法活動指導、賭博、毒品、菸草、酒精、暴力、血腥

**警告模式**（謹慎處理）:
政治敏感、醫療建議、財務建議、法律建議

---

## 關鍵方法

| 方法 | 說明 |
|------|------|
| `check_content(text)` | 三級檢查，返回 `(通過?, 原因, 風險等級)` |
| `sanitize_response(original)` | 淨化回應：高風險完全替換，中風險過濾 |
| `check_risk_level(text)` | 返回 `RiskLevel` 枚舉 |
| `get_violation_info(text)` | 返回詳細 `SafetyCheckResult` |
| `llm_secondary_filter(text)` | LLM 二次審查（框架預留） |
| `enable()` / `disable()` | 開關控制 |

### SafetyCheckResult

```python
@dataclass
class SafetyCheckResult:
    passed: bool
    risk_level: str
    violation_type: Optional[str]
    violation_details: Optional[str]
    suggestion: Optional[str]
```

---

## 處理策略

- **嚴格違規**: 返回固定拒絕文案
- **中度違規**: 使用正則替換為 `[已過濾內容]`
- **警告模式**: 僅標記風險，不阻斷
- **可選 LLM 二審**: 預留 `llm_secondary_filter()` 接口

---

## 設計亮點

1. **模式編譯優化**: 初始化時將關鍵詞列表編譯為正則表達式，避免每次調用時重編
2. **分級而非二元**: 不是簡單的通過/拒絕，而是四級風險評估
3. **可禁用**: 提供 `enable()/disable()` 用於測試場景
