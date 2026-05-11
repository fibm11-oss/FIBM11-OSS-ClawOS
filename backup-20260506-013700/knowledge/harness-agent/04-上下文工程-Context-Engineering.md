---
title: 上下文工程 Context Engineering
aliases:
  - Context Engineering
  - AGENTS.md
  - 知識管理
tags:
  - context-engineering
  - AGENTS-md
  - knowledge-management
  - core-concept
created: 2026-05-05
updated: 2026-05-05
type: concept
---

# 上下文工程（Context Engineering）

> "Anytime you find an agent makes a mistake, you take the time to engineer a solution such that the agent never makes that mistake again." — Mitchell Hashimoto

## 核心原則

**AGENTS.md 不是寫一次就忘的文檔，而是一個免疫系統**：每次 Agent 犯錯，就增加一條規則防止再犯。

## 為什麼超大 AGENTS.md 失敗了

OpenAI 團隊最早嘗試「一個超大 AGENTS.md」，四個失敗原因：
1. **上下文是稀缺資源**——巨大說明文件擠佔任務、程式碼和相關文檔空間
2. **過多指導等於沒有指導**——Agent 只會進行局部模式匹配
3. **內容會立刻過期**——單體手冊變成過時規則的墳場
4. **難以驗證**——單一 blob 不適合機械檢查，漂移不可避免

## 解決方案：漸進式披露

將 AGENTS.md 從百科全書轉變為**目錄（Table of Contents）**。

### 推薦結構（OpenAI）

```
AGENTS.md               ← 目錄表（~100 行）
ARCHITECTURE.md         ← 頂層領域地圖
docs/
├── design-docs/        ← 帶索引的架構決策
│   ├── index.md
│   ├── core-beliefs.md
│   └── ...
├── exec-plans/
│   ├── active/
│   ├── completed/
│   └── tech-debt-tracker.md
├── generated/
│   └── db-schema.md
├── product-specs/
├── references/         ← 外部庫文檔（為 LLM 重新格式化）
└── ...
```

### 三個具體做法

**做法 A：漸進式披露（Progressive Disclosure）**
- AGENTS.md 作為目錄表，指向深層文檔
- 約 100 行的簡短 AGENTS.md 注入上下文

**做法 B：每一行對應一個具體的過去錯誤**
```markdown
# Inspector AGENTS.md
- 使用 `zig build test` 而不是 `zig test`
- Inspector 模組使用 wasm target，不要用 native target 測試
- 不要修改 build.zig，除非明確要求
```

**做法 C：命令優先、代碼示例優於文字解釋**

### GitHub 2500+ 倉庫分析的 AGENTS.md 最佳特徵

- ✅ 把命令放在最前面
- ✅ 使用代碼示例而非文字解釋
- ✅ 設置清晰的邊界
- ✅ 精確指定技術棧
- ✅ 覆蓋六個核心領域：**命令、測試、項目結構、代碼風格、git 工作流、邊界**

## 知識管理原則

### Agent 可理解性是核心目標
- 倉庫首先為 **Agent 的可理解性**優化
- **任何 Agent 在運行時無法在上下文中訪問的東西實際上都不存在**
- 存在於 Google Docs、聊天線程或人們頭腦中的知識對系統不可訪問
- 只有倉庫本地、版本化的 artifact 是它能看到的

### 結構化知識庫設計
- 設計文檔被**編目和索引**，包括驗證狀態和**核心信念集**
- 架構文檔提供領域和包分層的頂層地圖
- 質量文檔為每個產品領域和架構層打分
- **計劃被視為一等 artifact**

### 機械化強制執行
- 專用的 linter 和 CI 任務驗證知識庫是否最新
- 定期運行的「文檔園藝」Agent 掃描過時或廢棄文檔
- JSON 優於 Markdown 追蹤狀態（Agent 不太可能意外覆蓋結構化數據）

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[03-Agent架構核心組件|核心組件]]
- [[05-Harness-Engineering-十大實踐|十大實踐]]
- [[10-對抗上下文腐爛|對抗上下文腐爛]]
