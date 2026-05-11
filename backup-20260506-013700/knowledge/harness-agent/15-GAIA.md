---
title: GAIA
aliases:
  - GAIA Benchmark
  - 通用AI助手基準
tags:
  - benchmark
  - GAIA
  - general-AI
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# GAIA

> **定義**：通用 AI 助手基準（General AI Assistant）
> **來源**：Meta FAIR / HuggingFace, 2023, ICLR
> **論文**：Mialon et al.

## 測量什麼

AI Agent 是否能回答對人類簡單但對 AI 需要多步工具使用的問題：
- 網頁瀏覽
- 檔案處理
- 計算
- 推理的組合

## 三個等級

| 等級 | 工具使用 | 最佳 Agent 表現 |
|------|---------|---------------|
| **L1** | 1-2 次工具使用 | ~90% |
| **L2** | 5-10 步 | ~60% |
| **L3** | 長鏈 + 檔案分析 | ~45% |

## 排行榜

| 排名 | Agent | 正確率 | 日期 |
|------|-------|--------|------|
| #1 | o1 + tools (OpenAI) | 75.6% | 2026 Feb |
| #2 | Gemini Ultra + tools | 72.3% | 2026 Jan |
| #3 | Claude 3.5 Sonnet + tools | 70.1% | 2026 Jan |
| #4 | HuggingFace Agents | 56.4% | 2025 Nov |
| — | 人類（非專家） | 92% | 基準 |

## 關鍵發現

- L1（~90%）和 L3（~45%）的差距顯示**多步推理中失敗的複合效應**
- Agent 失敗集中在**工具選擇錯誤** — 用錯工具而非用錯方法
- **Agent 與人類差距最小（16%）的基準**

## 缺點

- 精確匹配評分懲罰格式略有不同的正確答案
- 部分問題依賴隨時間變化的網頁內容
- L3 問題過難，統計分析雜訊大

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[18-ToolBench|ToolBench]]
