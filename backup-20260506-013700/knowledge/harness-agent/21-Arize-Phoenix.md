---
title: Arize Phoenix
aliases:
  - Phoenix
  - LLM 追蹤平台
tags:
  - tool
  - Arize-Phoenix
  - observability
  - tracing
  - open-source
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# Arize Phoenix

> **定義**：開源 LLM 追蹤與評估平台
> **來源**：Arize AI
> **官網**：https://phoenix.arize.com/
> **GitHub**：https://github.com/Arize-ai/phoenix

## 核心特性

- **框架無關** — 支持任何 LLM 應用
- **無廠商鎖定** — 完全開源
- **實時追蹤** — OpenTelemetry 基礎的儀表化
- **評估** — LLM 驅動的基準測試
- **實驗** — A/B 測試和實驗管理

## 安裝

```bash
pip install arize-phoenix
# 或帶子包
pip install arize-phoenix[evals]
```

## 核心功能

### 1. 追蹤（Tracing）
- 端到端 LLM 應用運行時追蹤
- OpenTelemetry 基礎的儀表化
- 支持嵌套 span 和屬性
- 實時查看和調試

### 2. 評估（Evaluation）
- LLM 作為評判（LLM-as-Judge）
- 預設和自定義評估指標
- 批量評估支持
- 實驗級別的評估比較

### 3. 可觀測性
- 延遲追蹤
- Token 使用監控
- 錯誤追蹤
- 性能異常檢測

## 與其他工具的定位

| 需求 | 推薦工具 |
|------|---------|
| 需要完整商業平台 | LangSmith |
| 需要開源追蹤 + UI | Arize Phoenix |
| 需要 50+ 評估指標 + Pytest | DeepEval |
| 需要輕量級追蹤 | OpenTelemetry 直接 |

## 適用場景

- 需要**免費開源**的 LLM 可觀測性方案
- **框架無關**的多模型環境
- 需要實時追蹤和調試能力
- 團隊協作的實驗管理

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[19-LangSmith|LangSmith]]
- [[20-DeepEval|DeepEval]]
