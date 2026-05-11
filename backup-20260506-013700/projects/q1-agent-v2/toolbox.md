---
title: "Q1 工具箱"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/agent]
status: active
---

# Q1 工具箱

> 文件：`core/toolbox.py` | 比喻：雙手 | v2.1.0

## 概述

為 Q1 Agent 提供與外部世界交互的能力，包含 8 個內建工具。

## 工具清單

| 工具 | 參數 | 說明 |
|------|------|------|
| `file_reader` | path, limit | 讀取文件內容 |
| `file_writer` | path, content | 寫入文件 |
| `list_dir` | path | 列出目錄 |
| `web_search` | query, max_results | DuckDuckGo 搜索 |
| `web_fetch` | url, max_length | 抓取網頁（去 HTML 標籤） |
| `get_time` | — | 獲取當前時間 |
| `system_info` | — | 獲取系統信息（CPU/記憶體/磁碟） |
| `shell` | command, timeout | 執行 shell 命令 |

## 安全機制

- `shell` 工具禁止危險命令：`rm -rf /`, `format`, fork bomb 等
- 所有工具調用返回統一的 `ToolResult`：`success`, `content`, `duration`, `error`

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/resilience-engine]]
- [[projects/q1-agent-v2/architecture-overview]]
