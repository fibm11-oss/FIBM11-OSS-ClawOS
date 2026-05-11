---
title: "WorkBuddy × Obsidian 整合方案"
created: 2026-05-04T15:45:00Z
modified: 2026-05-04T15:45:00Z
source: workbuddy
type: knowledge
tags:
  - tools/obsidian
  - tools/workbuddy
  - integration
status: active
category: tools
---

# 📚 WorkBuddy × Obsidian 整合方案

## 📖 摘要

利用 Obsidian Vault 本質是 Markdown 文件夾的特性，讓 WorkBuddy AI Agent 直接讀寫知識庫，實現「AI 產出 + 圖形化管理」的雙向工作流。

## 🔑 核心架構

### 交互方式
| 方式 | 說明 | 適用場景 |
|------|------|----------|
| **直接文件 I/O** | WorkBuddy 用 Read/Write/Edit 操作 .md 文件 | 知識寫入、記憶更新、任務管理 |
| **obsidian:// URI** | Bash 調用 `start obsidian://open?vault=...&file=...` | 快速在 UI 中打開筆記 |

### Vault 目錄結構
```
Obsidian Vault/
├── workbuddy/      # AI 專用（memory, skills, tasks, logs）
├── knowledge/      # 知識庫（programming, ai-ml, tools, concepts）
├── projects/       # 專案追蹤
├── daily/          # 每日日記
├── inbox/          # 快速捕捉
├── archive/        # 歸檔
├── MOCs/           # Map of Content（導航頁）
└── Templates/      # 筆記模板
```

## 💻 實作範例

### WorkBuddy 寫入知識
```markdown
# AI 直接調用 Write 工具
Write → C:/Users/tivol/OneDrive/文档/Obsidian Vault/knowledge/tools/new-topic.md
```

### Dataview 動態查詢（Obsidian 端）
````markdown
```dataview
TABLE type, status, file.mtime AS "最後修改"
FROM "workbuddy/memory" AND "knowledge"
WHERE status = "active"
SORT file.mtime DESC
LIMIT 20
```
````

### URI 協議打開筆記（Windows）
```bash
start obsidian://open?vault=Obsidian%20Vault&file=knowledge/tools/workbuddy-obsidian-integration
```

## 📝 YAML Frontmatter 標準

所有 AI 產出的筆記統一使用：
```yaml
---
title: "標題"
created: ISO8601時間戳
modified: ISO8601時間戳
source: workbuddy
type: knowledge | task | memory | project | daily
tags: [tag1, tag2]
status: active | archived | draft
---
```

## 🔗 相關連結

- [[MOCs/Home|🏠 Home]]
- [[knowledge/ai-ml]]

## 🌐 外部參考

- [Obsidian URI Protocol](https://obsidian.md/help/uri)
- [Dataview Plugin](https://blacksmithgu.github.io/dataview/)
- [Templater Plugin](https://silentvoid13.github.io/Templater/)

## 💡 個人心得

這個架構的最大優勢是**零依賴**——不需要運行任何服務，Obsidian 和 WorkBuddy 完全通過共享文件系統協作。Vault 既是 AI 的知識庫，也是用戶的可視化管理界面。

## 🔗 相關連結
- [[MOCs/Home]]

## 🔗 相關連結
- [[MOCs/Knowledge-MOC]]