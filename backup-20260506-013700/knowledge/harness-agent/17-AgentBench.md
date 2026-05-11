---
title: AgentBench
aliases:
  - Agent Bench
  - 多環境綜合基準
tags:
  - benchmark
  - AgentBench
  - multi-environment
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# AgentBench

> **定義**：最早的綜合性 Agent 評估框架之一
> **來源**：THUDM（清華大學），2023
> **arXiv**：2308.03688
> **GitHub**：https://github.com/THUDM/AgentBench

## 概述

涵蓋 **8 種多樣化環境**，建立商業與開源 agent 的比較基準：
- 網購
- 資料庫操作
- 程式編寫
- 等多種任務類型

## 優點
- ✅ 涵蓋廣泛的真實世界任務
- ✅ 建立了比較商業與開源 agent 的基線

## 缺點
- ❌ 主要聚焦任務完成度，而非軌跡品質
- ❌ 對 agent 推理能力的反思有限
- ❌ 閉合環境，與真實開放環境有差距

## 適用場景

需要快速、廣泛地比較不同 agent 在多種任務上的整體表現時。

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[18-ToolBench|ToolBench]]
- [[13-WebArena|WebArena]]
