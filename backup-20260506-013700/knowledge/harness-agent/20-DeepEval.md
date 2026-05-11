---
title: DeepEval
aliases:
  - Deep Eval
  - LLM 評估框架
tags:
  - tool
  - DeepEval
  - evaluation
  - open-source
  - testing
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# DeepEval

> **定義**：開源 LLM 評估框架，專為測試和基準測試 LLM 應用設計
> **來源**：Confident AI
> **官網**：https://deepeval.com/
> **GitHub**：https://github.com/confident-ai/deepeval

## 核心特性

- **50+ 即插即用指標** — 覆蓋 Agent、RAG、聊天機器人等
- **類 Pytest 設計** — 熟悉的測試介面
- **批量數據集評估** — 大規模基準測試
- **組件級追蹤** — 檢索器、Agent、工具調用等細粒度分析
- **並行執行** — 一行命令跑所有測試

## 核心指標

| 類別 | 指標 |
|------|------|
| **Hallucination** | 幻覺檢測 |
| **Answer Relevancy** | 答案相關性 |
| **Faithfulness** | 忠實度 |
| **RAGAS** | RAG 評估套件 |
| **Toxicity** | 有毒性檢測 |
| **Bias** | 偏見檢測 |
| **GEval** | 通用 LLM 評估 |

## 使用方式

### Pytest 集成
```python
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

metric = AnswerRelevancyMetric(threshold=0.7)
test_case = LLMTestCase(
    input="什麼是 Agent Harness？",
    actual_output="Agent Harness 是...",
    retrieval_context=["..."]
)
assert_test(test_case, [metric])
```

### 獨立指標使用
```python
from deepeval.metrics import HallucinationMetric
metric = HallucinationMetric()
score = metric.measure(actual_output, context)
```

### 批量評估
```bash
deepeval evaluate --dataset-path my_dataset.json
```

## 適用場景

- 需要 **50+ 評估指標**的全面評估
- **Pytest 風格**的單元測試驅動開發
- 需要本地運行的開源方案
- RAG 系統的專項評估

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[19-LangSmith|LangSmith]]
- [[21-Arize-Phoenix|Arize Phoenix]]
- [[11-Agent-評估基準總覽|評估基準]]
