---
title: 閉環驗證與 Build-Verify Loop
aliases:
  - Build Verify Loop
  - 閉環驗證
tags:
  - verification
  - build-verify
  - langchain
  - testing
  - best-practice
created: 2026-05-05
updated: 2026-05-05
type: concept
---

# 閉環驗證與 Build-Verify Loop

> "The most common failure pattern was that the agent wrote a solution, re-read its own code, confirmed it looks ok, and stopped." — LangChain

模型有**第一個看似合理方案偏見**（first plausible solution bias）。不主動驗證，就等於開環控制。

## LangChain 四步循環

| 步驟 | 名稱 | 具體操作 |
|------|------|---------|
| 1 | **規劃與發現** | 讀取任務 → 掃描代碼庫 → 基於任務規範和驗證方法構建計劃 |
| 2 | **構建** | 實現計劃，同時構建測試 |
| 3 | **驗證** | 運行測試 → 讀取完整輸出 → **對照原始需求**（而非自己的代碼）比較 |
| 4 | **修復** | 分析錯誤 → 回溯原始規範 → 修復問題 |

## 三個關鍵中間件

### 1. PreCompletionChecklistMiddleware
- 在 Agent 嘗試退出前攔截
- 強制它對照任務規範運行驗證
- 類似「Ralph Wiggum Loop」

### 2. LoopDetectionMiddleware
- 追蹤每個文件的編輯次數
- 同一文件編輯超過 N 次後，注入上下文：「考慮重新審視你的方案」
- 幫助 Agent 從 doom loop 中恢復（同一個壞方案反覆微調 10+ 次）

### 3. 推理計算「三明治」策略

| 策略 | 推理強度 | 成功率 |
|------|---------|--------|
| 純高推理 | 全程高 | 53.9%（Agent 超時） |
| 中等推理 | 全程中 | 63.6% |
| **三明治策略** | **高-中-高** | **66.5%** |

- **規劃階段**：高推理（充分理解問題）
- **實現階段**：中等推理（節省時間/token）
- **驗證階段**：高推理（捕獲錯誤）

## 成果

僅改變 harness（模型固定）：
- **52.8% → 66.5%**（+13.7 分）
- 排名從 Top 30 → Top 5

## 標準測試流程

```
測試用例與數據集 → Agent Harness 引擎 → 初始化被測 AI Agent
→ 工具調用 → Mock 模擬環境 → 返回模擬響應 → Agent
→ 最終回答 → Harness 引擎 → 計算指標 → 評估報告
```

## 高級測試技巧

| 技巧 | 說明 |
|------|------|
| **LLM-as-a-Judge** | 使用能力更強的模型根據評分標準評估 Agent 輸出質量 |
| **軌跡分析** | 分析 Agent 的思考-動作序列，確保不是通過錯誤邏輯得到正確答案 |
| **混沌工程** | 故意向 Mock 環境注入故障，測試 Agent 的錯誤恢復能力 |

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[05-Harness-Engineering-十大實踐|十大實踐]]
- [[11-Agent-評估基準總覽|評估基準]]
