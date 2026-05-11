---
title: "Programming 編程技術"
created: 2026-05-04T15:45:00Z
modified: 2026-05-05T04:00:00Z
source: workbuddy
type: knowledge
tags:
  - programming/python
  - programming/bash
  - programming/workflow
status: active
category: programming
---

# 💻 Programming 編程技術

## 📖 摘要

本筆記整理日常開發中常用的編程技巧、腳本模式和工作流自動化方案，聚焦於 Python、Bash/PowerShell 以及 AI Agent 集成相關技術。

## 🔑 核心概念

### 1. WorkBuddy 環境下的腳本模式

| 語言 | 適用場景 | 執行方式 |
|------|----------|----------|
| **Python** | 數據處理、AI API 調用、自動化腳本 | `python script.py` |
| **Bash** | 文件操作、系統命令、文本處理 | 直接 Bash 工具調用 |
| **PowerShell** | Windows 環境管理、註冊表操作 | PowerShell 工具調用 |
| **JavaScript/Node.js** | Web API 集成、JSON 處理 | `node script.js` |

### 2. 文件 I/O 最佳實踐

```python
# WorkBuddy 推薦的文件操作模式
import os
from pathlib import Path

VAULT_PATH = Path(r"C:\Users\tivol\OneDrive\文档\Obsidian Vault")

def safe_read(filepath: str) -> str:
    """安全讀取文件，處理編碼和不存在的情況"""
    path = VAULT_PATH / filepath if not os.path.isabs(filepath) else Path(filepath)
    if not path.exists():
        return f"Error: File not found: {path}"
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="gbk", errors="ignore")

def safe_write(filepath: str, content: str) -> bool:
    """安全寫入文件，確保目錄存在"""
    path = VAULT_PATH / filepath if not os.path.isabs(filepath) else Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_text(content, encoding="utf-8")
        return True
    except Exception as e:
        print(f"Write failed: {e}")
        return False
```

### 3. Git 工作流集成

```bash
# WorkBuddy Vault 的推薦 Git 操作
cd "/c/Users/tivol/OneDrive/文档/Obsidian Vault"

# 每日提交記錄
git add .
git commit -m "chore: daily sync $(date +%Y-%m-%d)"
git push origin main
```

## 💻 實作範例

### Obsidian 筆記批量處理腳本

```python
#!/usr/bin/env python3
"""批量檢查和修復 YAML frontmatter"""

import yaml
from pathlib import Path

def fix_frontmatter(md_file: Path):
    """確保每個 .md 文件都有規範的 YAML frontmatter"""
    content = md_file.read_text(encoding="utf-8")
    
    if not content.startswith("---"):
        # 添加默認 frontmatter
        header = f"""---
title: "{md_file.stem}"
created: 2026-05-04T15:45:00Z
modified: {md_file.stat().st_mtime}
source: workbuddy
type: knowledge
tags: []
status: active
category: general
---

"""
        md_file.write_text(header + content, encoding="utf-8")
        print(f"Fixed: {md_file.name}")

# 批量處理知識庫
vault = Path(r"C:\Users\tivol\OneDrive\文档\Obsidian Vault\knowledge")
for md in vault.rglob("*.md"):
    fix_frontmatter(md)
```

### Bash 快速工具函數

```bash
#!/bin/bash

# Obsidian Vault 路徑
VAULT="/c/Users/tivol/OneDrive/文档/Obsidian Vault"

# 搜索包含關鍵詞的筆記
search_notes() {
    local keyword=$1
    grep -r --include="*.md" -l "$keyword" "$VAULT/knowledge/" | head -20
}

# 統計各分類筆記數量
note_stats() {
    echo "Knowledge notes by category:"
    find "$VAULT/knowledge/" -name "*.md" -exec grep -h "^category:" {} \; | \
        sort | uniq -c | sort -rn
}
```

## 📝 詳細說明

### YAML Frontmatter 規範模板

所有 WorkBuddy 生成的筆記必須包含：

| 字段 | 類型 | 必填 | 說明 |
|------|------|------|------|
| title | string | ✅ | 標題（繁體中文） |
| created | datetime | ✅ | ISO8601 格式創建時間 |
| modified | datetime | ✅ | ISO8601 格式修改時間 |
| source | string | ✅ | `workbuddy` \| `manual` \| `imported` |
| type | string | ✅ | `knowledge` \| `project` \| `daily` \| `memory` \| `moc` |
| tags | array | ✅ | 標籤列表（建議使用斜杠分類） |
| status | string | ❌ | `active` \| `draft` \| `archived` |
| category | string | ❌ | 知識分類（programming, ai-ml, tools, concepts） |

## 🔗 相關連結

- [[MOCs/Knowledge-MOC]]
- [[knowledge/tools/workbuddy-obsidian-integration]]
- [[Templates/knowledge-note]]

## 🌐 外部參考

- [Python pathlib Documentation](https://docs.python.org/3/library/pathlib.html)
- [Obsidian Templater Syntax](https://silentvoid13.github.io/Templater/)

## 💡 個人心得

在 WorkBuddy + Obsidian 的組合中，**文件即接口**。所有 AI 與知識庫的交互都通過標準 Markdown 文件完成。這意味著：
1. 任何文本編輯器都可以修改筆記
2. Git 可以追蹤所有變更歷史
3. Bash/Python 腳本可以直接處理內容

這種「零依賴」架構是本地部署的最大優勢。

## 🔗 相關連結
- [[MOCs/Home]]

## 🔗 相關連結
- [[MOCs/Knowledge-MOC]]