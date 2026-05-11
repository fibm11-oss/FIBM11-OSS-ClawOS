---
title: ToolBench
aliases:
  - Tool Bench
  - 工具使用基準
tags:
  - benchmark
  - ToolBench
  - tool-use
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# ToolBench

> **定義**：工具使用能力專項評估基準
> **來源**：Qin et al., 2023
> **arXiv**：2307.16789

## 概述

專門評估 Agent 的**工具使用能力**：
- 提供**標準化 API 格式**來測試 agent 選擇和使用工具的能力
- 涵蓋 **16,000+ 真實世界 API**

## 優點
- ✅ 專門針對日益重要的工具使用能力
- ✅ 標準化 API 方法提升可重現性
- ✅ 大規模 API 覆蓋

## 缺點
- ❌ 焦點較窄
- ❌ 可能無法反映真實世界工具互動的全部挑戰
- ❌ 不評估工具調用的上下文理解

## 適用場景

需要評估 agent 的外部工具/API 調用能力時，如函數呼叫、API 整合場景。

## 與其他基準的關係

| 基準 | 聚焦 | 與 ToolBench 的關係 |
|------|------|---------------------|
| AgentBench | 綜合能力 | ToolBench 是其工具維度的深化 |
| GAIA | 通用助手 | GAIA 使用工具，ToolBench 專門評估工具 |
| SWE-bench | 代碼工程 | SWE-bench 的工具使用是特定場景 |

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[15-GAIA|GAIA]]
- [[17-AgentBench|AgentBench]]
