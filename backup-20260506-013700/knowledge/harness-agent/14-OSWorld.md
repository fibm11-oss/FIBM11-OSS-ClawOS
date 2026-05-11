---
title: OSWorld
aliases:
  - OS World
  - 桌面OS基準
tags:
  - benchmark
  - OSWorld
  - desktop
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# OSWorld

> **定義**：多模態 Agent 在真實電腦環境中處理開放式任務的基準
> **來源**：HKU / Salesforce, 2024

## 測量什麼

AI Agent 是否能使用完整桌面作業系統：
- 開啟應用程式
- 編輯文件
- 管理檔案
- 設定系統
- 串接多應用工作流

## 運作方式

1. Agent 透過截圖和鍵盤/滑鼠操作控制虛擬機
2. 任務涵蓋 Office、瀏覽器、檔案管理器、終端、系統設定
3. 評估檢查 Agent 操作後的實際 OS 狀態
4. 部分任務需串接多個應用

## 排行榜

| 排名 | Agent | 成功率 | 日期 |
|------|-------|--------|------|
| #1 | Claude 3.5 Sonnet (computer use) | 22.0% | 2026 Jan |
| #2 | UI-TARS (ByteDance) | 18.8% | 2025 Dec |
| #3 | SeeClick + GPT-4o | 16.2% | 2025 Nov |
| #4 | CogAgent | 13.7% | 2025 Oct |
| — | 人類表現 | 72.4% | 基準 |

## 關鍵發現

- 即使最好的 Agent 也只能解決不到 1/4 的任務
- Agent 在需要精確空間推理的任務上最弱（拖放、視窗調整、選單導航）
- 多應用工作流的失敗率是單一應用的 ~3 倍
- **Agent 與人類差距最大（50%）的基準**

## 缺點

- 基於 VM 的評估緩慢且成本高
- 偏向 Linux（Ubuntu）
- 螢幕解析度和渲染差異導致視覺 Agent 脆弱
- 無多輪互動（無法要求澄清）

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[13-WebArena|WebArena]]
