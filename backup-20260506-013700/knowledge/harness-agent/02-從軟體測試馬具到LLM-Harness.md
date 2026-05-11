---
title: 從軟體測試馬具到 LLM Harness 的歷史演變
aliases:
  - Harness History
  - Harness演變
tags:
  - harness
  - history
  - evolution
  - core-concept
created: 2026-05-05
updated: 2026-05-05
type: concept
---

# 從軟體測試馬具到 LLM Harness 的歷史演變

## 三個時代的演變

### 第一代：軟體測試馬具（Software Test Harness）

在傳統軟體工程中，「harness」指**測試馬具**——一組為了自動化測試而創建的腳本和工具，用來：
- 提供測試輸入
- 捕獲輸出
- 模擬依賴（Mock/Stub）
- 驗證結果

特點：輸入輸出確定性、可重複、白盒/黑盒測試

### 第二代：強化學習環境（RL Environment）

在強化學習時代，harness 演變為**訓練和評估環境**：
- OpenAI Gym / Gymnasium
- 模擬器（Atari、MuJoCo、CARLA）
- 獎勵函數 + 狀態空間 + 動作空間

特點：交互式、多步決策、環境作為教師

### 第三代：LLM Agent Harness（2024-至今）

LLM Agent Harness 是前兩代的**收斂融合**：
- 繼承了軟體測試的**確定性驗證**
- 繼承了 RL 環境的**交互式探索**
- 新增了 LLM 的**語義理解與推理**

## 概念收斂路徑

```
軟體測試 Harness          RL 訓練環境           LLM Agent Harness
┌─────────────┐      ┌──────────────┐      ┌──────────────────┐
│ 確定性輸入  │      │  獎勵信號    │      │  確定性 + 語義   │
│ 預期輸出    │ ───► │  狀態空間    │ ───► │  多步推理鏈      │
│ Mock 依賴   │      │  動作空間    │      │  工具調用 + 沙盒 │
│ 結果驗證    │      │  環境模擬    │      │  軌跡分析        │
└─────────────┘      └──────────────┘      └──────────────────┘
```

## 關鍵時間線

| 時間 | 事件 |
|------|------|
| 2023.08 | AgentBench 發布（THUDM），首批系統性 Agent 評估 |
| 2023.08 | WebArena 發布（CMU），真實網頁環境基準 |
| 2023.11 | GAIA 發布（Meta FAIR），通用 AI 助手基準 |
| 2024.01 | SWE-bench 發布（Princeton），軟體工程基準 |
| 2024.04 | OSWorld 發布（HKU/Salesforce），桌面 OS 基準 |
| 2024.08 | OpenAI 開始 Codex 零人工代碼實驗 |
| 2025.01 | SWE-bench Verified 發布 |
| 2025.08 | τ-bench 發布（Sierra AI），客服互動基準 |
| 2025.12 | RE-bench 發布（METR），研究工程基準 |
| 2026.02 | Martin Fowler 發布 Harness Engineering 初始備忘錄 |
| 2026.03 | OpenAI 發布 Harness Engineering 實踐報告 |
| 2026.03 | Stripe 公開 Minions 系統與 Harness 機制 |
| 2026.04 | Martin Fowler 正式發布完整 Harness Engineering 文章 |
| 2026.04 | Agent Harness Survey（110+ 論文系統性綜述）發布 |

## 從「測試」到「工程」的範式轉移

傳統測試馬具：**被動驗證**（寫完代碼再測試）
Harness Engineering：**主動工程**（設計環境讓 Agent 第一次就做對）

> "Our most difficult challenges now center on designing environments, feedback loops, and control systems." — OpenAI

> "模型不運行系統。系統運行模型。這個反轉就是一切。" — Stripe

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[01-Agent-Harness-定義與本質|定義與本質]]
- [[05-Harness-Engineering-十大實踐|十大實踐]]
