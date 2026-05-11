---
title: OpenAI Codex Harness 實踐
aliases:
  - Codex Practice
  - OpenAI Harness
  - 百萬行零人工代碼
tags:
  - case-study
  - openai
  - codex
  - harness
  - production
created: 2026-05-05
updated: 2026-05-05
type: case-study
---

# OpenAI Codex Harness 實踐

> 五個月、一百萬行代碼、零行手寫 — 人類工程師角色從「代碼作者」變為「系統設計師」

## 實驗背景

| 項目 | 數值 |
|------|------|
| 時間 | 2025 年 8 月底開始，持續五個月 |
| 起點 | 空倉庫 |
| 骨架 | 全部由 Codex CLI 基於 GPT-5 生成 |
| 代碼規模 | **約 100 萬行** |
| PR 數量 | **約 1500 個被合併** |
| 團隊規模 | 從 3 名擴展到 7 名工程師 |
| 產出效率 | 平均每工程師每天 **3.5 個 PR** |
| 用戶採用 | 數百名內部日常使用者 |
| 人工程式碼貢獻 | **零行** |

## Harness 結構

### AGENTS.md 體系
- 88 個 AGENTS.md 文件
- 每個子系統一個
- 頂層 AGENTS.md 作為目錄表（約 100 行）

### 分層架構
```
Types → Config → Repo → Service → Runtime → UI
```
由 CI 級別的 linter 強制檢查，Linter 本身也是 Codex 寫的。

### 可觀測性棧
每個 git worktree 有獨立的：
- Vector
- Victoria Logs
- Victoria Metrics
- 分佈式追蹤

### Chrome DevTools Protocol
- DOM 快照
- 截圖捕獲
- 瀏覽器導航

## 關鍵經驗

### 工程師角色的重新定義
核心聚焦於**系統、腳手架和槓桿效應**。

### 早期瓶頸
早期進展比預期慢，不是 Codex 能力不足，而是**環境沒有被充分定義**。Agent 缺乏實現高層目標所需的工具、抽象和內部結構。

### 問題解決模式
失敗時的解決方案**幾乎從來不是「讓 Agent 再試一次」**：
> 「缺少了什麼能力？我們如何讓 Agent 既能理解這種能力，又能遵守相關約束？」

### 交互方式
- 人類**幾乎完全透過 prompt**與系統交互
- 流程：工程師描述任務 → 運行 Agent → Agent 自動打開 PR
- 隨時間推移，**幾乎所有 PR 評審都交給 Agent 之間互相完成**

## 十條核心教訓

| # | 教訓 |
|---|------|
| 1 | **環境定義比模型能力更重要** |
| 2 | **不要重試，要升級環境** |
| 3 | **知識必須在倉庫中** |
| 4 | **漸進式披露是關鍵** |
| 5 | **架構約束是早期先決條件** |
| 6 | **機械化強制執行** |
| 7 | **垃圾回收模式優於周期性重構** |
| 8 | **最小化阻塞門控** |
| 9 | **黃金原則防止模式漂移** |
| 10 | **「無聊」的技術更容易被 Agent 建模** |

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[05-Harness-Engineering-十大實踐|十大實踐]]
- [[28-量化證據與案例研究|量化證據]]
