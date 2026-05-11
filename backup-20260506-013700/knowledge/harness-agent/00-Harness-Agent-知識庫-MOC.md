---
title: Harness Agent 知識庫
aliases:
  - Agent Harness
  - Harness Engineering
tags:
  - harness
  - agent
  - LLM
  - MOC
  - knowledge-base
created: 2026-05-05
updated: 2026-05-05
type: map-of-content
---

# Harness Agent 知識庫

> **Agent = Model + Harness** — LangChain

本知識庫系統性地收錄了 Agent Harness 的學術研究、工程實踐、工具鏈與評估框架。

## 核心定義

**Agent Harness** 是 AI Agent 中除模型本身之外的所有部分：系統提示詞、工具、基礎設施、編排邏輯、中間件和反饋回路。Harness Engineering 是構建和維護這些系統的工程學科。

**黃金原則：Humans steer. Agents execute.（人類掌舵，Agent 執行）**

## 知識地圖

### 一、核心概念
- [[01-Agent-Harness-定義與本質|Agent Harness 定義與本質]] — 正式定義、歷史演變、核心公式
- [[02-從軟體測試馬具到LLM-Harness|歷史演變路線]] — 從傳統軟體測試馬具到 RL 環境到 LLM Harness
- [[03-Agent架構核心組件|Agent 架構核心組件]] — 記憶、規劃、工具調用、推理
- [[04-上下文工程-Context-Engineering|上下文工程]] — AGENTS.md、漸進式披露、知識管理

### 二、設計與架構
- [[05-Harness-Engineering-十大實踐|Harness Engineering 十大實踐]] — 來自 OpenAI、Stripe、Anthropic、LangChain
- [[06-前饋與反饋控制系統|前饋與反饋控制系統]] — Guides vs Sensors、計算型 vs 推斷型
- [[07-架構約束與質量保證|架構約束與質量保證]] — 分層架構、Linter、CI 門禁
- [[08-閉環驗證與Build-Verify-Loop|閉環驗證 Build-Verify Loop]] — LangChain 四步循環、三明治策略
- [[09-會話間記憶管理|會話間記憶管理]] — Anthropic 雙體架構、JSON 追蹤
- [[10-對抗上下文腐爛|對抗上下文腐爛]] — 壓縮、工具調用卸載、技能漸進披露

### 三、評估基準
- [[11-Agent-評估基準總覽|Agent 評估基準總覽]] — 7 大基準對比：SWE-bench、RE-bench、HCAST 等
- [[12-SWE-bench|SWE-bench]] — 軟體工程基準
- [[13-WebArena|WebArena]] — 真實網頁環境基準
- [[14-OSWorld|OSWorld]] — 桌面作業系統基準
- [[15-GAIA|GAIA]] — 通用 AI 助手基準
- [[16-tau-bench|tau-bench]] — 工具-Agent-用戶互動基準
- [[17-AgentBench|AgentBench]] — 多環境綜合基準
- [[18-ToolBench|ToolBench]] — 工具使用專項基準

### 四、工具鏈與平台
- [[19-LangSmith|LangSmith]] — Agent 可觀測性與評估平台
- [[20-DeepEval|DeepEval]] — 開源 LLM 評估框架
- [[21-Arize-Phoenix|Arize Phoenix]] — 開源 LLM 追蹤與評估平台
- [[22-OpenAI-Codex-Harness-實踐|OpenAI Codex Harness 實踐]] — 百萬行零人工代碼實驗

### 五、前沿研究
- [[23-ICLR-2025-Agent-論文精選|ICLR 2025 Agent 論文精選]] — 6 篇關鍵論文
- [[24-ArXiv-2026-04-Agent-研究前沿|2026年4月 ArXiv Agent 研究前沿]] — 10 篇趨勢論文
- [[25-Awesome-Agent-Harness-論文清單|Awesome Agent Harness 論文清單]] — 110+ 篇論文資源

### 六、最佳實踐
- [[26-開發最佳實踐|開發最佳實踐]] — 五大實踐與常見錯誤
- [[27-生產部署檢查清單|生產部署檢查清單]] — 從零到生產的完整路徑
- [[28-量化證據與案例研究|量化證據與案例研究]] — 各團隊的數據驅動結果

## 關鍵參考
- Martin Fowler: [Harness Engineering for Coding Agent Users](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering.html)
- OpenAI: Harness Engineering with Codex (2026)
- Survey: [Agent Harness for LLM Agents: A Survey](https://www.preprints.org/manuscript/202604.0428) (2026)
- GitHub: [Awesome-Agent-Harness](https://github.com/Gloriaameng/Awesome-Agent-Harness)
