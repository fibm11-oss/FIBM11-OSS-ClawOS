---
title: SWE-bench
aliases:
  - SWE-bench Verified
  - 軟體工程基準
tags:
  - benchmark
  - SWE-bench
  - software-engineering
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# SWE-bench

> **定義**：軟體工程基準（驗證子集），由 Princeton NLP / OpenAI 開發
> **論文**：Jimenez et al., 2023（驗證版 2024）
> **官網**：https://www.swebench.com/

## 測量什麼

AI Agent 是否能自主解決**真實的 GitHub Issues**：
- 讀取代碼庫
- 定位 Bug
- 撰寫修補程式
- 通過現有測試套件

## 運作方式

1. Agent 收到 GitHub Issue 描述和相關 commit 的完整倉庫
2. 必須產生解決 Issue 的代碼修補程式
3. 修補程式透過專案自身的單元/整合測試驗證
4. 只有所有相關測試通過且無現有測試破壞才算「解決」

## 排行榜

| 排名 | Agent | 解決率 | 日期 |
|------|-------|--------|------|
| #1 | codex-1 (OpenAI) | 62.3% | 2026 Feb |
| #2 | Claude 3.5 Sonnet + SWE-agent | 55.0% | 2026 Jan |
| #3 | Amazon Q Developer | 52.4% | 2025 Dec |
| #4 | Devlo | 50.8% | 2026 Jan |
| #5 | AutoCodeRover v2 | 47.6% | 2025 Nov |

## 關鍵發現

- **框架與模型品質同樣重要** — 同一模型可因 Agent 框架不同而差異 15+ 點
- Agent 在大型代碼庫（>100k 行）中仍感困難，**定位（localization）是瓶頸**
- 多數已解決的 Issue 是小型、局部 Bug 修復 — 跨檔架構變更仍極度困難

## 缺點/限制

- 僅限 Python — 無 JavaScript、Rust、Go 等語言覆蓋
- Issue 是自包含的；真實工程涉及跨倉庫依賴與模糊需求
- 基於測試的驗證可能漏掉未被現有測試覆蓋的微妙退化
- 驗證子集部分由 OpenAI 協助策展，引發中立性疑慮

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[22-OpenAI-Codex-Harness-實踐|OpenAI Codex 實踐]]
