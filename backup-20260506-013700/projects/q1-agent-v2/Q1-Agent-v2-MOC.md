---
title: "Q1 Agent v2 專案導航"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: moc
tags: [projects/q1-agent-v2, moc]
status: active
---

# Q1 Agent v2 專案導航

> 從「被動工具」進化為「自演化數字生命體」的原創 AI Agent 操作系統。

---

## 專案概覽

- **名稱**: Q1 Agent v2
- **路徑**: `C:\Users\tivol\OneDrive\桌面\Q1Agent_v2`
- **核心哲學**: 自演化數字生命體
- **目標函數**: `min(Error) + max(Reasoning) + max(Generalization)`
- **使命**: 成為創造者最值得信賴的認知夥伴
- **設計憲法**: `.workbuddy/DESIGN_CONSTITUTION.md`

## 架構概覽

Q1 Agent v2 由 **11 個核心模組** + **6 個訓練管線模組** + **3 個外圍系統** 組成，全部由 `core/agent.py` 中的 `Q1Agent` 類作為系統總線進行編排。

### 核心模組群

| 模組 | 文件 | 比喻 | 職責 |
|------|------|------|------|
| 節律引擎 | `core/rhythm.py` | 心臟 | 六爻雙旋四相位循環 |
| 能量系統 | `core/energy.py` | 新陳代謝 | 上下文能量管理 |
| 感知輸入 | `core/perception.py` | 感官系統 | 用戶輸入解析 |
| 元認知 | `core/metacognition.py` | 前額葉皮層 | 效能監控與自適應 |
| 記憶層 | `core/memory.py` | 海馬體 | 長期記憶持久化 |
| LLM 客戶端 | `core/llm_client.py` | 語言中樞 | 多後端模型接入 |
| 行動輸出 | `core/action.py` | 運動皮層 | 回應與工具管理 |
| 安全邊界 | `core/safety.py` | 免疫系統 | 內容安全審查 |
| 心跳引擎 | `core/heartbeat.py` | 潛意識 | 背景自主內省 |
| 韌性引擎 | `core/resilience.py` | 自癒機制 | 錯誤分類與自動修正 |
| 工具箱 | `core/toolbox.py` | 雙手 | 外部世界交互 |
| 提示詞引擎 | `core/prompt.py` | 內在語言 | 動態系統提示詞生成 |

### 訓練管線群

| 模組 | 文件 | 職責 |
|------|------|------|
| LoRA 訓練器 | `core/training/trainer.py` | 執行 LoRA 微調 |
| 數據收集器 | `core/training/collector.py` | 高質量樣本收集 |
| 經驗回放 | `core/training/replay.py` | 防止災難性遺忘 |
| 元學習器 v4 | `core/training/meta_learner_v4.py` | 自適應價值函數 |
| 混合調度器 | `core/training/hybrid_scheduler.py` | 多觸發條件訓練 |
| 適配器管理 | `core/training/adapter_manager.py` | LoRA 適配器管理 |

## 知識筆記索引

### 架構相關
- [[projects/q1-agent-v2/architecture-overview]] — 完整架構解析
- [[projects/q1-agent-v2/agent-orchestrator]] — Q1Agent 系統總線

### 核心模組（各一篇詳解）
- [[projects/q1-agent-v2/rhythm-engine]] — Q6 雙旋節律引擎
- [[projects/q1-agent-v2/energy-system]] — 上下文能量管理
- [[projects/q1-agent-v2/perception-module]] — 感知輸入系統
- [[projects/q1-agent-v2/metacognition-module]] — 元認知監控
- [[projects/q1-agent-v2/memory-system]] — 記憶層架構
- [[projects/q1-agent-v2/llm-client]] — LLM 客戶端
- [[projects/q1-agent-v2/action-module]] — 行動輸出管理
- [[projects/q1-agent-v2/safety-guard]] — 安全邊界
- [[projects/q1-agent-v2/heartbeat-engine]] — 自主心跳
- [[projects/q1-agent-v2/resilience-engine]] — 韌性引擎
- [[projects/q1-agent-v2/toolbox]] — 工具箱
- [[projects/q1-agent-v2/prompt-engine]] — 提示詞引擎

### 訓練管線（各一篇詳解）
- [[projects/q1-agent-v2/training-pipeline]] — 訓練管線總覽
- [[projects/q1-agent-v2/lora-trainer]] — LoRA 訓練器
- [[projects/q1-agent-v2/data-collector]] — 訓練數據收集器
- [[projects/q1-agent-v2/experience-replay]] — 經驗回放緩衝區
- [[projects/q1-agent-v2/meta-learner]] — 元學習器 v4
- [[projects/q1-agent-v2/hybrid-scheduler]] — 混合學習調度器

### 配置與部署
- [[projects/q1-agent-v2/configuration-guide]] — 配置指南
- [[projects/q1-agent-v2/primal-memory-system]] — 原始記憶系統
- [[projects/q1-agent-v2/project-memory]] — 項目長期記憶

### 工作日誌
- [[projects/q1-agent-v2/journal-2026-05-01]] — 原始記憶銘刻日誌
- [[projects/q1-agent-v2/journal-2026-05-05]] — Obsidian 建設與審查體系日誌

## 相關鏈接

- [[MOCs/Projects-MOC]]
- [[MOCs/Home]]
