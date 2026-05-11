---
title: LangSmith
aliases:
  - LangSmith Platform
  - Agent 可觀測性
tags:
  - tool
  - LangSmith
  - observability
  - evaluation
  - langchain
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# LangSmith

> **定義**：框架無關的 AI Agent 和 LLM 可觀測性、評估和部署平台
> **來源**：LangChain
> **官網**：https://www.langchain.com/langsmith-platform

## 核心能力

### 1. 追蹤（Tracing）
- 完整的 Agent 執行追蹤
- 每一個提示詞、工具調用和內部思考的可見性
- 基於 OpenTelemetry 的儀表化

### 2. 評估（Evaluation）
- 12 種評估方法
- LLM-as-a-Judge 支持
- 自定義評估指標
- 結構化數據集管理

### 3. 部署（Deployment）
- Agent 版本管理
- A/B 測試
- 生產環境監控

## LangSmith 評估方法

| 方法 | 說明 |
|------|------|
| **Criteria Eval** | 基於自定義標準的 LLM 評分 |
| **Reference Example** | 與預設參考答案對比 |
| **Labeled Criteria** | 標註數據的標準評估 |
| **Auto-Eval** | 自動化評估流程 |
| **Trajectory Eval** | 軌跡品質評估 |
| **Tool Call Eval** | 工具調用正確性 |
| **Embedding Distance** | 語義相似度 |

## 評估數據集構建

1. **數據集**由示例集合構成
2. 每個示例包含**輸入**和**預期輸出**（參考或標籤）
3. 支持從運行歷史自動創建數據集
4. 版本化管理和協作

## 與 LangChain 的集成

```python
# 基本配置
import os
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "your-api-key"
os.environ["LANGCHAIN_PROJECT"] = "my-agent-project"
```

## 與其他工具的對比

| 特性 | LangSmith | Arize Phoenix | DeepEval |
|------|-----------|---------------|----------|
| 定位 | 全平台 | 開源追蹤 | 開源測試 |
| 價格 | 商業（有免費層） | 免費開源 | 免費開源 |
| 追蹤 | ✅ | ✅ | ✅ |
| 評估 | ✅ 強大 | ✅ 基礎 | ✅ 50+ 指標 |
| 部署 | ✅ | ❌ | ❌ |

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[20-DeepEval|DeepEval]]
- [[21-Arize-Phoenix|Arize Phoenix]]
- [[08-閉環驗證與Build-Verify-Loop|閉環驗證]]
