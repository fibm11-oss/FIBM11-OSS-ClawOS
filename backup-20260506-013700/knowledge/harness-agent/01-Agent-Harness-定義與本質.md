---
title: Agent Harness 定義與本質
aliases:
  - Harness Definition
  - 什么是Harness
tags:
  - harness
  - agent
  - definition
  - core-concept
created: 2026-05-05
updated: 2026-05-05
type: concept
---

# Agent Harness 定義與本質

## 核心公式

> **Agent = Model + Harness** — LangChain

- **Model** 提供智能（接收文字/圖像/音頻/影片，輸出文字）
- **Harness** 讓智能變得有用——除模型本身之外的每一塊程式碼、配置和執行邏輯
- **「如果你不是模型，你就是 Harness」**

## 正式定義

**Agent Harness（智能體馬具/測試台）** 是一個自動化的、隔離的測試環境，專為評估和支撐自主 AI Agent 而設計。

### 三大核心作用
1. **安全第一**：充當沙盒（Sandbox），防止失控 Agent 執行破壞性操作
2. **確定性測試**：將 LLM 非確定性的輸出轉化為可測量、可重複的測試用例
3. **防止無限循環**：自動檢測並攔截陷入循環推理模式的 Agent

### Martin Fowler 的兩層劃分
- **Builder Harness**：coding agent 建造者已內建的 harness（system prompt、程式碼檢索、編排系統）
- **User Harness**：使用者為自己的用例和系統所構建的**外層 harness**

## Harness 包含什麼

| 組件 | 說明 |
|------|------|
| **System Prompts** | 系統提示詞，定義 Agent 的行為邊界和工作方式 |
| **Tools, Skills, MCPs** | 工具、技能、MCP 及其描述，擴展 Agent 的能力邊界 |
| **Bundled Infrastructure** | 捆綁的基礎設施（檔案系統、沙箱、瀏覽器） |
| **Orchestration Logic** | 編排邏輯（子 Agent 生成、交接、模型路由） |
| **Hooks/Middleware** | 鉤子/中間件，用於確定性執行（壓縮、續接、Lint 檢查） |

## 為什麼模型本身不足以成為 Agent？

開箱即用的模型無法：
- 在交互間保持**持久狀態**
- **執行程式碼**
- 訪問**即時知識**
- **搭建環境**並安裝包以完成工作

## 核心哲學

> **Humans steer, Agents execute.（人類駕馭，Agent 執行）**

人類的工作：排列優先順序、定義意圖、設計環境、建立反饋循環
Agent 的工作：執行

## 設計模式本質

> **期望的行為（或想要修復的問題）→ 幫助模型實現這一點的 Harness 設計**

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[02-從軟體測試馬具到LLM-Harness|歷史演變]]
- [[03-Agent架構核心組件|核心組件]]
- [[05-Harness-Engineering-十大實踐|十大實踐]]
