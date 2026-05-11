---
tags:
  - AI-Agents
  - OpenSource
  - Architecture
  - NousResearch
source_url: https://hermesagentai.cn/
created: 2026-05-05T01:04:00+08:00
---

# Hermes Agent 架構與特性深度解析

## 概述
**Hermes Agent** 是由 Nous Research 於 2026 年 2 月開源的自主 AI Agent 框架。它不僅僅是一個簡單的代碼補全工具，而是一個具備自我進化、持久記憶和自動技能學習能力的複雜系統。其核心口號是：*"Self-improving AI agent with built-in learning loop."*

## 1. 分佈式與多端連接架構
Hermes Agent 採用分佈式子代理（Sub-Agent）設計，能夠在隔離的環境中並行處理複雜工作流。
- **Gateway Process**: 單一閘道進程允許 Hermes 同時接入超過 15 個訊息平台（包括 Telegram, Discord, Slack, WeChat Work, Feishu 等），確保所有渠道共享統一的記憶與人格。
- **MCP 協議集成 (v0.6.0+)**: 原生支持 Model Context Protocol，並引入了 MCP OAuth 2.1 認證，可直接調用任何支持 MCP 的工具或服務。

## 2. 六層部署後端架構
為了適應不同的算力需求與隱私場景，Hermes 提供了極其靈活的部署環境：
1. Local execution (本地執行)
2. Docker container sandbox (沙盒容器化)
3. SSH remote execution (遠程服務器)
4. Daytona (Serverless/Collaborative 協作)
5. Singularity HPC (高性能計算集群)
6. Modal Serverless (按需喚醒，近乎零閒置成本)

## 3. 核心記憶層 (Memory Layers)
拒絕無狀態交互，Hermes 依靠兩個自主管理的文件來維持持久的個性與知識：
- **MEMORY.md**: 存儲環境事實和過去互動中習得的教訓。
- **USER.md**: 專門記錄特定用戶的偏好設定。
- **底層技術**: 利用 SQLite FTS5 (全文檢索) 結合 LLM 摘要技術，高效檢索相關上下文。系統會定期評估哪些信息值得寫入這些持久化文件。

## 4. GEPA 自我進化引擎與技能學習
這是 Hermes Agent 與其他框架的根本區別，具備閉環的自我優化能力：
- **GEPA Engine**: 行為記錄 $\to$ 效果評估 $\to$ 策略優化 $\to$ 技能沉澱。它能在短短 100~500 次評估中完成策略迭代（對比傳統 RL 的數萬次）。
- **自動技能生成 (Skill Generation)**: Agent 在完成複雜任務後，會自動將解決方案提煉為 Markdown 格式的技能文件 (`agentskills.io` 標準)。
- **分層披露**: 技能具備 Level 0 (摘要) ~ Level 2 (深度參考)，並且隨著使用次數的增加而持續自我優化。

---
**備註**: Hermes Agent 展示了 Agent 從"一次性工具"向"長期數字夥伴"演進的明確路線圖，特別是在自學習和記憶持久化方面表現出領先的架構設計。

## 🔗 相關連結
- [[MOCs/Home]]

## 🔗 相關連結
- [[MOCs/Knowledge-MOC]]