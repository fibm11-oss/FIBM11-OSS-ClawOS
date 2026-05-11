---
title: ICLR 2025 Agent 論文精選
aliases:
  - ICLR 2025
  - Agent Papers
tags:
  - research
  - ICLR-2025
  - papers
  - frontier
created: 2026-05-05
updated: 2026-05-05
type: research
---

# ICLR 2025 Agent 論文精選

> ICLR 2025 收錄的多篇 Agent 相關前沿論文

## 1. AgentBench: Evaluating LLMs as Agents
- **來源**：ICLR 2024/2025
- **機構**：多機構合作
- **貢獻**：最早的系統性 LLM-as-Agent 評估框架
- **影響**：建立了 Agent 評估的標準範式
- **詳見**：[[17-AgentBench|AgentBench]]

## 2. GAIA: A Generalized AI Assistant Benchmark
- **來源**：ICLR 2025
- **機構**：Meta FAIR / HuggingFace
- **貢獻**：通用 AI 助手的分級評估
- **詳見**：[[15-GAIA|GAIA]]

## 3. 聲明式反射運行時協議
- **arXiv**：2604.07236
- **核心**：將 Agent 狀態、置信度信號、守衛動作外化為可檢查的運行時結構
- **關鍵發現**：顯式世界模型規劃比貪婪基線提升 **24.1pp 勝率**
- **方法**：後驗信念跟蹤 + 顯式世界模型規劃 + 符號級內反射 + 稀疏 LLM 修訂

## 4. AgentGate: 輕量級結構化路由引擎
- **arXiv**：2604.06696
- **核心**：候選感知的 Agent 路由引擎，約束決策問題建模
- **關鍵發現**：**3B-7B 開源模型即可實現競爭性能**
- **方法**：雙階段路由（動作決策 + 結構化實例化）

## 5. Qualixar OS: Agent 編排操作系統
- **arXiv**：2604.06392
- **核心**：首個應用層 Agent 編排操作系統
- **規模**：10 個 LLM 提供商、8+ Agent 框架、7 種傳輸協議
- **亮點**：12 種多智能體拓撲執行語義、三層模型路由

## 6. T-STAR: 認知樹 Agent 自我修正
- **arXiv**：2604.07165
- **核心**：Tree-structured Self-Taught Agent Rectification
- **方法**：認知樹統一軌跡 + 思想嫁接 + Bradley-Terry 外科損失
- **應用**：多輪 Agent 策略優化

## 研究趨勢總結

| 趨勢 | 代表論文 | 核心方向 |
|------|---------|---------|
| 架構模組化 | AgentGate, Qualixar OS | 輕量路由、統一編排 |
| 白盒可解釋 | 聲明式反射協議 | 外化推理、可檢查狀態 |
| 自我修正 | T-STAR | 認知樹、思想嫁接 |
| 多智能體協作 | EmoMAS, KD-MARL | 情感策略、知識蒸餾 |
| 評估基準 | EVGeoQA, ATANT | 動態評估、AI 連續性 |

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[24-ArXiv-2026-04-Agent-研究前沿|2026-04 前沿]]
- [[25-Awesome-Agent-Harness-論文清單|論文清單]]
