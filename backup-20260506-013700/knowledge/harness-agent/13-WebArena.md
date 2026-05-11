---
title: WebArena
aliases:
  - Web Arena
  - 網頁環境基準
tags:
  - benchmark
  - WebArena
  - web
  - evaluation
created: 2026-05-05
updated: 2026-05-05
type: reference
---

# WebArena

> **定義**：真實網頁環境自主 Agent 基準，由 CMU 開發
> **論文**：Zhou et al., 2023
> **arXiv**：2307.13854

## 測量什麼

AI Agent 是否能在真實網站上完成真實任務：
- 購物
- 論壇管理
- 代碼倉庫導航
- 內容管理和地圖任務

## 運作方式

1. 五個自託管網站：電商（OneStopShop）、論壇（Reddit 克隆）、GitLab、CMS、OpenStreetMap
2. Agent 收到自然語言指令（如「找到最便宜的無線滑鼠並加入購物車」）
3. 透過瀏覽器動作互動：點擊、輸入、滾動、導航
4. 以功能正確性衡量成功

## 排行榜

| 排名 | Agent | 成功率 | 日期 |
|------|-------|--------|------|
| #1 | AgentOccam (GPT-4o) | 39.5% | 2026 Jan |
| #2 | AWM + GPT-4o | 35.5% | 2025 Nov |
| #3 | SteP + GPT-4o | 33.1% | 2025 Oct |
| #4 | BrowserGym + Claude 3.5 | 31.2% | 2025 Dec |
| #5 | WebVoyager + GPT-4V | 26.4% | 2025 Sep |

## 關鍵發現

- 原始模型（14%）vs Agent 框架（35%+）→ **框架比模型更重要**
- Agent 在需要長動作序列（>15 步）的任務上最容易失敗
- 視覺基礎 Agent 正在追上 DOM 基礎 Agent，但仍落後約 5%

## 缺點

- 自託管網站是靜態快照，無動態內容
- 任務設計上無歧義，與真實網頁任務不同
- 不評估效率（用 200 個動作完成 3 個動作的任務也算通過）
- 不測試錯誤恢復

---

## 相關筆記
- [[11-Agent-評估基準總覽|基準總覽]]
- [[14-OSWorld|OSWorld]]
