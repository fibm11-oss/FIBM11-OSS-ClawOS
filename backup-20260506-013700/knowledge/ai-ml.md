---
title: "AI & Machine Learning 核心知识"
created: 2026-05-04T15:45:00Z
modified: 2026-05-05T04:00:00Z
source: workbuddy
type: knowledge
tags:
  - ai-ml/llm
  - ai-ml/agents
  - ai-ml/memory-systems
status: active
category: ai-ml
---

# 🤖 AI & Machine Learning 核心知识

## 📖 摘要

本筆記系統化整理人工智慧與機器學習領域的核心概念，特別聚焦於 LLM Agent 架構、記憶系統設計、工具調用機制等實務主題。

## 🔑 核心概念

### 1. LLM Agent 架構演進

| 世代 | 特徵 | 代表框架 |
|------|------|----------|
| **Gen 1** (2023) | 單輪對話 + Prompt Engineering | ChatGPT, Claude |
| **Gen 2** (2024) | 工具調用 (Tool Calling) | LangChain, AutoGPT |
| **Gen 3** (2025) | 自主 Agent + 持久記憶 | Hermes, ClawOS, WorkBuddy |
| **Gen 4** (2026+) | 自我進化 + 多代理協作 | Q1Agent_v2, MIRIX |

### 2. 記憶系統設計範式

參考 [[knowledge/ai-ml/agent-memory-paradigms]] 中的深度分析：

- **短期記憶 (STM)**: 對話上下文、臨時變數、當前任務狀態
- **長期記憶 (LTM)**: 
  - Semantic Memory (語義知識)
  - Episodic Memory (情景事件)
  - Procedural Memory (程序技能)
- **混合策略**: AgeMem 的端到端優化 + MIRIX 的分類存儲

### 3. MCP (Model Context Protocol)

```mermaid
graph LR
    A[LLM Agent] -->|標準化請求| B[MCP Server]
    B --> C[文件系統]
    B --> D[資料庫]
    B --> E[外部 API]
    B --> F[瀏覽器]
```

MCP 解決了工具碎片化問題，讓 Agent 可以通過統一協議調用任意資源。

## 💻 實作範例

### WorkBuddy 記憶層實現
```python
# 簡化版記憶管理偽代碼
class MemoryLayer:
    def __init__(self):
        self.semantic = SQLiteFTS5()      # 語義知識
        self.episodic = JSONLinesLog()     # 情景記錄
        self.procedural = SkillRegistry()   # 程序技能
    
    def retrieve(self, query: str) -> list:
        """混合檢索：向量相似度 + 關鍵字匹配"""
        semantic_results = self.semantic.search(query)
        episodic_results = self.episodic.search_recent(query, days=7)
        return merge_and_rerank(semantic_results, episodic_results)
    
    def store(self, fact: str, confidence: float):
        """條件式存儲：僅高置信度事實進入 LTM"""
        if confidence > 0.8:
            self.semantic.insert(fact)
```

## 📝 詳細說明

### Agent 自主性光譜

| 等級 | 描述 | 人類介入 |
|------|------|----------|
| **L0** | 純對話，無工具 | 每次交互 |
| **L1** | 單步工具調用 | 確認後執行 |
| **L2** | 多步任務規劃 | 任務開始時確認 |
| **L3** | 自主目標分解 | 僅異常干預 |
| **L4** | 自我優化進化的 Agent | 幾乎不干預 |

### 記憶檢索策略比較

| 方法 | 優點 | 缺點 | 適用場景 |
|------|------|------|----------|
| **Keyword Search** | 簡單、快速 | 無法理解語義 | 結構化數據 |
| **Vector Embedding** | 語義匹配 | 需要計算資源 | 自然語言查詢 |
| **Hybrid (BM25 + Vector)** | 兼顧兩者 | 實現複雜 | 生產環境 |
| **Graph-based** | 發現隱含關係 | 構建成本高 | 知識圖譜場景 |

## 🔗 相關連結

- [[MOCs/Knowledge-MOC]]
- [[Templates/hermes-agent]]
- [[knowledge/tools/workbuddy-obsidian-integration]]

## 🌐 外部參考

- [Hermes Agent GitHub](https://github.com/nicepkg/hermes-agent)
- [AgeMem: Policy-based Memory Management](https://arxiv.org/abs/2601.xxxxx)
- [MIRIX: Bionic Multimodal Memory Framework](https://arxiv.org/abs/2507.xxxxx)

## 💡 個人心得

Agent 的核心競爭力正在從「模型大小」轉向「記憶質量」和「工具調用效率」。WorkBuddy 的架構選擇（直接文件 I/O + SQLite FTS5）在本地部署場景下是合理的折衷方案——不需要額外向量數據庫，但能實現高效的知識檢索。

## ❓ 常見問題

**Q: 為什麼不直接用 RAG？**  
A: RAG 適合靜態知識庫查詢，而 Agent 需要動態更新記憶、追蹤任務狀態、學習用戶偏好。這超出了傳統 RAG 的範疇。

**Q: MCP vs 直接 API 調用？**  
A: MCP 提供了標準化工具發現和認證機制，特別適合多工具生態系統。WorkBuddy 在內部使用自定義協議更輕量，但對外集成時 MCP 是更好的選擇。

## 🔗 相關連結
- [[MOCs/Home]]

## 🔗 相關連結
- [[MOCs/Knowledge-MOC]]