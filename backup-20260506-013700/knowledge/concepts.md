---
title: "Concepts 概念與理論"
created: 2026-05-04T15:45:00Z
modified: 2026-05-05T04:00:00Z
source: workbuddy
type: knowledge
tags:
  - concepts/knowledge-management
  - concepts/pkm
  - concepts/obsidian-workflow
status: active
category: concepts
---

# 🧠 Concepts 概念與理論

## 📖 摘要

本筆記整理知識管理、個人知識體系 (PKM)、Obsidian 工作流等核心概念，作為構建高效 AI + 人類協作系統的理論基礎。

## 🔑 核心概念

### 1. PKM (Personal Knowledge Management) 演進路線

| 階段 | 方法論 | 工具代表 |
|------|--------|----------|
| **收集** | 快速捕捉，不整理 | 剪藏插件、Inbox 資料夾 |
| **組織** | 標籤 + 分類結構 | Obsidian Folders, Tags |
| **連接** | 雙向鏈接建立知識網絡 | WikiLinks ``, Backlinks |
| **內化** | 用自己的話重寫 (Zettelkasten) | MOCs, Daily Notes |
| **產出** | 組合知識創作新內容 | Dataview 查詢、模板系統 |

### 2. Zettelkasten (卡片盒筆記法) vs Obsidian 實踐

| 傳統 Zettelkasten | Obsidian 適應版 |
|-------------------|-----------------|
| 每個想法獨立卡片 | 每個 `.md` 文件是一個原子筆記 |
| 手動編號 (202405041230) | 文件名即識別符，Obsidian 自動管理鏈接 |
| 單向引用 (ID 引用 ID) | 雙向鏈接 + Backlinks 視圖 |
| 紙質卡片盒 | Git 版本控制 + 云同步 |

### 3. MOC (Map of Content) 設計原則

MOC 是 Obsidian 生態中的**人工索引頁**，用於組織主題相關的筆記網絡。

```mermaid
graph TD
    A[🏠 Home MOC] --> B[[MOCs/Knowledge-MOC]]
    A --> C[[MOCs/Projects-MOC]]
    A --> D[[MOCs/Home]]
    
    B --> E[ai-ml.md]
    B --> F[programming.md]
    B --> G[tools/workbuddy-integration.md]
    
    E --> H[Templates/agent-memory-paradigms]
    E --> I[Templates/hermes-agent]
```

**MOC 最佳實踐：**
- ✅ 使用 Dataview 插件動態生成列表（自動更新）
- ✅ 每個 MOC 聚焦單一主題域
- ❌ 不要手動維護鏈接列表（容易過時）
- ❌ 避免超過 3 層的 MOC 嵌套

### 4. WorkBuddy × Obsidian 協作模式

| 角色 | WorkBuddy (AI) | Obsidian (Human) |
|------|----------------|------------------|
| **內容生成** | AI 寫入新筆記、更新 YAML frontmatter | 用戶審閱、補充心得 |
| **知識檢索** | Bash `grep` / Python 腳本搜索 | Obsidian Search + Graph View |
| **任務管理** | TaskCreate/Update API | Checkbox 手動勾選 |
| **記憶維護** | 每日追加到 memory/YYYY-MM-DD.md | 定期整理歸檔 |

## 💻 實作範例

### Dataview 查詢模板

````markdown
```dataview
// 顯示所有活躍的 AI 相關知識筆記
TABLE type AS "類型", status AS "狀態", file.mtime AS "最後修改"
FROM "knowledge" AND "workbuddy/memory"
WHERE contains(tags, "ai-ml") OR contains(tags, "AI-Agents")
SORT file.mtime DESC
```
````

### 自動生成 MOC 的 Templater 腳本

````javascript
// Templater: auto-moc.js
const dv = app.plugins.plugins.dataview.api;
const notes = dv.pages('"knowledge"').where(p => p.category === "ai-ml");
let content = `---\ntitle: "AI-ML MOC Auto"\nsource: templater\n---\n# AI & ML 知識地圖\n\n`;
for (const note of notes) {
    content += `-  \`${note.status}\`\n`;
}
tp.file.append(content);
````

## 📝 詳細說明

### Obsidian 插件生態定位

| 插件 | 用途 | WorkBuddy 集成方式 |
|------|------|-------------------|
| **Dataview** | 動態查詢筆記數據庫 | AI 生成符合查詢條件的 YAML frontmatter |
| **Templater** | 高級模板系統 | AI 使用相同變數語法保持兼容 |
| **Calendar** | 日曆視圖管理 Daily Notes | Bash 直接創建 `daily/YYYY-MM-DD.md` |
| **Git** | 版本控制集成 | WorkBuddy 可調用 git 命令提交變更 |
| **Excalidraw** | 手繪圖/白板 | AI 生成描述，用戶在 Excalidraw 中可視化 |

## 🔗 相關連結

- [[MOCs/Knowledge-MOC]]
- [[knowledge/tools/workbuddy-obsidian-integration]]
- [[Templates/knowledge-note]]

## 🌐 外部參考

- [Zettelkasten Method](https://zettelkasten.de/introduction/)
- [Obsidian Help: Mapping Content](https://help.obsidian.md/How+to/Multiple+pointers)
- [Dataview Plugin Docs](https://blacksmithgu.github.io/dataview/)

## 💡 個人心得

MOC 的本質是**降低認知負載的索引機制**。在 WorkBuddy + Obsidian 架構中：
1. AI 負責「數據層」——確保 YAML frontmatter 正確、文件結構一致
2. MOC 負責「導航層」——用 Dataview 動態聚合內容
3. 用戶負責「決策層」——決定什麼值得長期保留、什麼需要行動

三層分離讓知識管理從「整理負擔」變成「自動流動的過程」。

## 🔗 相關連結
- [[MOCs/Home]]

## 🔗 相關連結
- [[MOCs/Knowledge-MOC]]