---
title: "LLM 客戶端"
created: 2026-05-05T17:10:00+08:00
modified: 2026-05-05T17:10:00+08:00
source: workbuddy
type: knowledge
tags: [projects/q1-agent-v2, core-module, ai-ml/llm]
status: active
---

# LLM 客戶端

> 文件：`core/llm_client.py` | 比喻：語言中樞 | v2.1.0

## 概述

統一封裝對各種 LLM 後端的調用，支持多種推理模式和自動降級。

## 支持的後端

| Provider | 說明 | 使用方式 |
|----------|------|----------|
| `llama_cpp` | llama-cpp-python 直接載入 GGUF | 需要 model_path |
| `openai_compatible` | OpenAI 相容 API | LM Studio / vLLM |
| `openai` | OpenAI 官方 API | 需要 api_key |
| `ollama` | Ollama 本地服務 | 端口 11434 |
| `mock` | 模擬模式 | 測試用 |

## 當前配置

```yaml
provider: "openai_compatible"
base_url: "http://localhost:1234/v1"
model: "Qwen3.6-27B-Q4_K_M"
model_path: "C:/Users/tivol/.lmstudio/models/.../Qwen3.6-27B-Q4_K_M.gguf"
n_ctx: 8192
n_gpu_layers: -1
```

## 關鍵特性

### 重試邏輯
指數退避重試：`wait_time = 2^attempt + random(0, 1)`，最多 3 次。

### 自動降級
初始化失敗時自動降級到 Mock 模式。

### chat_completion 降級
如果 `create_chat_completion` 失敗，自動降級到 `create_completion`。

### 回應格式
統一的 `LLMResponse` 數據類：`content`, `model`, `provider`, `usage`, `finish_reason`, `latency`。

## 統計追蹤

- `total_calls` / `successful_calls` / `failed_calls`
- `total_tokens`
- `success_rate` / `avg_tokens_per_call`

## 相關鏈接

- [[projects/q1-agent-v2/Q1-Agent-v2-MOC]]
- [[projects/q1-agent-v2/configuration-guide]]
- [[projects/q1-agent-v2/architecture-overview]]
