---
tags:
  - Q1Agent
  - module
  - config
  - yaml
  - settings
created: 2026-05-05
aliases:
  - 配置指南
  - Configuration
---

# 配置指南 (Configuration Guide)

> **源碼**: `config/default.yaml` (~97 行)
> **格式**: YAML
> **加載**: `main.py` 中通過 `yaml.safe_load()` 讀取

---

## 配置結構

```yaml
# ── 節律引擎 (Rhythm Engine) ──
rhythm:
  i: 0              # XOR 位置 A
  j: 1              # XOR 位置 B
  b_init: 0         # 偏置初始值

# ── 能量系統 (Energy System) ──
energy:
  alpha: 0.7        # EMA 平滑係數
  base_levels:
    seed: 0.4       # 播種期基線
    sprout: 0.8     # 萌芽期基線
    bloom: 0.6      # 綻放期基線
    fruit: 0.3      # 果實期基線

# ── 記憶系統 ──
memory:
  path: "./q1_memory"

# ── 元認知監控 ──
monitor:
  window_size: 200

# ── 學習系統 ──
learning:
  save_interval: 100   # 每 100 步保存一次
```

---

## LLM 配置

```yaml
llm:
  provider: "openai_compatible"    # llama_cpp | openai_compatible | ollama | mock
  model_path: "Qwen3.6-27B-Q4_K_M.gguf"
  mmproj_path: "mmproj-Qwen3.6-27B-BF16.gguf"   # 可選多模態
  model: "Qwen3.6-27B-Q4_K_M"
  base_url: "http://localhost:1234/v1"           # LM Studio
  api_key: "lm-studio"
  n_ctx: 8192
  n_gpu_layers: -1      # -1 = 全部 GPU
  max_retries: 3
  timeout: 300
```

### Provider 切換

```yaml
# LM Studio（當前）
provider: "openai_compatible"
base_url: "http://localhost:1234/v1"

# Ollama（備選）
provider: "ollama"
base_url: "http://localhost:11434"
model: "qwen2.5:14b"

# 原生 llama.cpp
provider: "llama_cpp"
model_path: "/path/to/model.gguf"

# 測試模式
provider: "mock"
```

---

## 工具系統配置

```yaml
tools:
  enabled: true
  max_tool_iterations: 20      # 工具調用最大迭代
  command_timeout: 30          # shell 超時（秒）
  max_output_length: 10000     # 輸出截斷
  auto_approve_categories:     # 自動審批類別
    - utility
    - self
    - memory
    - web
```

---

## 心跳配置

```yaml
heartbeat:
  enabled: true
  interval_seconds: 300        # 5 分鐘
  introspect_on_idle: true
  max_introspection_turns: 3
```

---

## Dashboard 配置

```yaml
dashboard:
  host: "127.0.0.1"
  port: 8765
```

---

## 提示詞配置

```yaml
prompt:
  template_dir: "config/prompts"
  default_template: "system_prompt.jinja2"
```

---

## 其他開關

```yaml
safety:
  enabled: true

observability:
  enabled: true
```

---

## 配置要點

1. **節律參數**: `i` 和 `j` 決定 XOR 翻轉位置，不同組合產生不同的卦象序列模式
2. **能量 alpha**: 0.7 表示 70% 保留歷史能量，30% 接收新輸入——偏向穩定
3. **LLM provider**: 修改 `provider` 即可切換後端，代碼自動適配
4. **max_tool_iterations**: 20 次，設計為避免自救死鎖
5. **auto_approve_categories**: 這些類別的工具不需要用戶確認即可執行
