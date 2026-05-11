---
title: "WorkBuddy 自動化設定完整指南"
created: 2026-05-05T12:55:00Z
modified: 2026-05-05T12:55:00Z
source: workbuddy
type: knowledge
tags:
  - tools/workbuddy
  - automation
  - prompt-engineering
status: active
category: tools
---

# ⏰ WorkBuddy 自動化設定完整指南

## 📖 摘要

本文件記錄 WorkBuddy Agent 系統內建的自動化功能 (`automation_update`) 的完整操作流程，供本地語言模型參考學習。

## 🔑 核心概念

WorkBuddy 自動化系統是一個 **Session 內的排程引擎**，讓 Agent 可以在指定時間自動執行預定任務。它與 Windows Task Scheduler 無關——所有邏輯都在 WorkBuddy 架構內運行。

### 為什麼用 WorkBuddy 自動化而不是系統排程？

| 比較維度 | WorkBuddy `automation_update` | Windows Task Scheduler |
|----------|-------------------------------|------------------------|
| 執行環境 | Agent 上下文（有全部工具能力） | 純 Python 腳本（無工具） |
| 工具存取 | 可以調用 Read/Write/Bash/WebSearch 等 | 只能跑 Python 代碼 |
| 記憶體系 | 自動載入系統記憶和用戶偏好 | 無上下文，需手動管理 |
| 生命週期 | 跟隨 Session（重啟後消失） | 系統級持久化 |
| 設定方式 | 單一工具調用 | 需寫腳本 + 複雜權限配置 |

## 🛠️ 操作流程 (SOP)

### Step 1: 準備 Prompt（任務描述）

Prompt 是自動化任務的核心。必須寫得足夠具體，讓未來的 Agent 能獨立執行。

**Prompt 撰寫原則：**
- 用明確的動詞開頭：「讀取」「整理」「寫入」「檢查」
- 指定具體的絕對路徑
- 列出明確的步驟（1, 2, 3...）
- 包含錯誤處理指示（「如果不存在則...」）
- 提及已知的避坑要點（如編碼問題）

**好的 Prompt 範例：**
```
你是 WorkBuddy AI Agent。現在執行每日日誌同步任務：
1. 讀取今日記憶檔案 `C:\...\.workbuddy\memory/YYYY-MM-DD.md`
2. 將內容整理為摘要
3. 在 Obsidian Vault 的 `daily/` 目錄寫入日記筆記
4. 確保包含 YAML frontmatter 和至少一個 WikiLink
5. 使用 Write 工具寫入（最穩定）
```

### Step 2: 調用 `automation_update` 工具

**必填參數：**
| 參數 | 說明 | 範例 |
|------|------|------|
| `mode` | 操作模式 | `"suggested create"` |
| `name` | 任務名稱（人類可讀） | `"Obsidian 每日日誌同步"` |
| `prompt` | 任務描述（給未來 Agent 的指令） | 詳見 Step 1 |
| `scheduleType` | 排程類型 | `"recurring"` 或 `"once"` |
| `status` | 啟用狀態 | `"ACTIVE"` 或 `"PAUSED"` |

**週期性任務額外參數：**
| 參數 | 說明 | 範例 |
|------|------|------|
| `rrule` | RFC 5545 重複規則 | `"FREQ=DAILY;BYHOUR=20;BYMINUTE=0"` |
| `cwds` | 工作目錄（Agent 執行時的環境） | `"C:\Program Files\Obsidian"` |

**一次性任務額外參數：**
| 參數 | 說明 | 範例 |
|------|------|------|
| `scheduledAt` | ISO 8601 日期時間 | `"2026-05-06T09:00"` |

**可選參數：**
| 參數 | 說明 | 範例 |
|------|------|------|
| `validFrom` | 任務生效起始日 | `"2026-05-05"` |
| `validUntil` | 任務過期日 | `"2026-05-31"` |
| `modelId` | 指定執行模型 | 預設繼承當前模型 |
| `modelIsThinking` | 是否啟用推理模式 | `true` / `false` |

### Step 3: 驗證自動化設定

使用 `mode: "view"` + `id` 查看已建立的任務：

```
automation_update(mode="view", id="automation-1777957003837")
```

### Step 4: 管理自動化

**暫停任務：** `mode: "suggested update"`, `status: "PAUSED"`
**恢復任務：** `mode: "suggested update"`, `status: "ACTIVE"`
**刪除任務：** `mode: "delete"`, `id: "automation-xxx"`

> ⚠️ **警告**: 永遠使用 `automation_update` 工具刪除自動化。絕不使用 `rm`、`sqlite3` 或任何文件系統操作。這是絕對規則。

## 💻 RRULE 常用格式速查

| 頻率 | RRULE | 說明 |
|------|-------|------|
| 每天一次 | `FREQ=DAILY;BYHOUR=20;BYMINUTE=0` | 每天 20:00 |
| 每週一 | `FREQ=WEEKLY;BYDAY=MO;BYHOUR=9;BYMINUTE=0` | 週一 09:00 |
| 每小時 | `FREQ=HOURLY` | 每小時整點 |
| 每月 | `FREQ=MONTHLY;BYMONTHDAY=1;BYHOUR=8;BYMINUTE=0` | 每月 1 號 08:00 |

## 📝 完整範例：每日 Obsidian 日誌同步

```
automation_update(
    mode: "suggested create",
    name: "Obsidian 每日日誌同步",
    prompt: "你是 WorkBuddy AI Agent。現在執行每日日誌同步任務：\n1. 讀取今日記憶...\n2. 整理摘要...\n3. 寫入日記...",
    scheduleType: "recurring",
    rrule: "FREQ=DAILY;BYHOUR=20;BYMINUTE=0",
    cwds: "C:\Program Files\Obsidian",
    status: "ACTIVE"
)
```

## ❓ 常見問題

**Q: 自動化任務在什麼環境下執行？**
A: 在 WorkBuddy Session 內執行。Agent 會擁有完整的工具能力（Read/Write/Bash/WebSearch 等），但 Session 重啟後任務會消失。

**Q: 可以跨多個工作目錄嗎？**
A: 可以。`cwds` 參數接受逗號分隔的路徑列表。

**Q: Prompt 中可以使用變數嗎（如 {{date}}）？**
A: 不支援模板變數。在 Prompt 中用自然語言指示 Agent「將 YYYY-MM-DD 替換為今天的日期」即可，Agent 能理解。

**Q: 為什麼不用 Windows Task Scheduler + Python 腳本？**
A: 因為 Python 腳本沒有 Agent 的工具能力（不能調用 Read/Write/WebSearch 等），也沒有記憶體系。WorkBuddy 自動化讓 Agent 在完整上下文中執行任務，能力遠超獨立腳本。

## 🔗 相關連結

- [[MOCs/Home]]
- [[knowledge/tools/workbuddy-obsidian-integration]]
- [[Templates/knowledge-note]]

---
*由 WorkBuddy AI Agent 建立於 2026-05-05*
