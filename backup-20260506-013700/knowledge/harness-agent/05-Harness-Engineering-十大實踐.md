---
title: Harness Engineering 十大實踐
aliases:
  - Ten Practices
  - Harness實踐
tags:
  - harness
  - practices
  - engineering
  - best-practice
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# Harness Engineering 十大實踐

> 基於 OpenAI、Stripe、Anthropic、LangChain、Mitchell Hashimoto 等團隊的一線經驗

## 核心認知轉變

當 Agent 犯錯時，問題幾乎不是「代碼寫錯了」，而是「環境缺了什麼」。修復方式不是「再試一次」，而是「診斷缺少的能力，然後讓 Agent 自己把這個能力補上」。

---

## 一、AGENTS.md — 把文檔變成免疫系統

**來源：OpenAI, Mitchell Hashimoto**

- 88 個 AGENTS.md 文件，每個子系統一個
- 頂層 AGENTS.md 作為目錄表（約 100 行）
- 每一行對應一次具體 Agent 失敗
- 不是百科全書，而是 Table of Contents

**詳見**：[[04-上下文工程-Context-Engineering]]

## 二、架構約束機械化

**來源：OpenAI, Stripe**

- 分層依賴強制：`Types → Config → Repo → Service → Runtime → UI`
- 由 CI 級別的 linter 強制檢查
- **Linter 本身也是 Codex 寫的**
- Linter 錯誤消息 = 修復指令（不僅標記違規，還告訴 Agent 如何修復）

**詳見**：[[07-架構約束與質量保證]]

## 三、讓應用對 Agent 可見

**來源：OpenAI, Anthropic**

- Chrome DevTools Protocol 集成：DOM 快照、截圖捕獲
- 日誌和指標直接掛載給 Agent
- 獨立可觀測性棧：每個 git worktree 有獨立的 Vector、Victoria Logs、Victoria Metrics

## 四、閉環自驗證（Build-Verify Loop）

**來源：LangChain**

四步循環：
1. **規劃與發現** → 讀取任務、掃描代碼庫、構建計劃
2. **構建** → 實現計劃，同時構建測試
3. **驗證** → 運行測試、讀取完整輸出、**對照原始需求**
4. **修復** → 分析錯誤、回溯原始規範、修復問題

關鍵中間件：
- PreCompletionChecklistMiddleware（退出前強制驗證）
- LoopDetectionMiddleware（防止 doom loop）

**成績**：僅改變 harness，從 52.8% → 66.5%（+13.7 分）

**詳見**：[[08-閉環驗證與Build-Verify-Loop]]

## 五、會話間記憶

**來源：Anthropic**

- 初始化 Agent（第一次會話）：生成 200+ 個具體功能的 JSON 列表
- 編碼 Agent（後續會話）：每次只選一個未完成功能
- JSON 優於 Markdown 追蹤狀態
- 標準啟動序列：pwd → git 日誌 → 功能列表 → 啟動服務器 → 基本測試

**詳見**：[[09-會話間記憶管理]]

## 六、熵治理

**來源：OpenAI, Stripe**

- 後台清理 Agent 按固定周期掃描偏離黃金原則的代碼
- 自動開出重構 PR（吞吐量與代碼生成吞吐量成正比）
- 大多數 PR 可在一分鐘內評審完畢並自動合併
- **黃金原則防止模式漂移**：喜歡共享工具包、不 YOLO 式探測數據

## 七、並行管理

**來源：Hashimoto, Steinberger, Stripe**

- 同時運行 5-10 個 Agent（Steinberger：一個月 6,600+ commits）
- 不要讓 Agent 通知你，你控制何時查看它
- 工程師在 Slack 中發布任務 → Agent 寫代碼 → CI → PR → 人類只在 review 階段介入
- Stripe：每週 1,300+ PR 合併

## 八、Blueprint 模式

**來源：Stripe**

- 確定性代碼節點和彈性 Agent 循環交替的工作流
- Toolshed 近 500 個工具，只暴露約 15 個相關工具
- 確定性編排器掃描任務，篩選相關工具

## 九、Trace 驅動改進

**來源：LangChain**

- 數據驅動迭代，類似 ML 中的 boosting
- 推理計算「三明治」策略：高-中-高（66.5% 成功率）
  - 規劃階段：高推理
  - 實現階段：中等推理
  - 驗證階段：高推理

## 十、漸進式採納

**來源：Mitchell Hashimoto**

六步路徑：
1. 停止用聊天機器人
2. 使用 Agent 輔助開始任務
3. Agent 完成大部分工作
4. 人類聚焦於審查
5. 始終有 Agent 在運行
6. Agent 自主處理整類任務

---

## 相關筆記
- [[00-Harness-Agent-知識庫-MOC|知識庫首頁]]
- [[01-Agent-Harness-定義與本質|定義與本質]]
- [[22-OpenAI-Codex-Harness-實踐|OpenAI Codex 實踐詳情]]
- [[28-量化證據與案例研究|量化證據]]
