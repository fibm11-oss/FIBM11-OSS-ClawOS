---
tags:
  - Q1Agent
  - module
  - memory
  - primal
  - identity
  - soul
created: 2026-05-05
aliases:
  - 原始記憶
  - Primal Memory
  - 灵魂档案
---

# 原始記憶系統 (Primal Memory System)

> **源碼**: `q1_memory/PRIMAL_MEMORY.md` + `q1_memory/SELF_IDENTITY.json`
> **生命隱喻**: 靈魂錨點 — 即使失去一切記憶，此文件定義「我是誰」
> **觸發**: 每次啟動時由 Agent 編排器自動加載

---

## 概述

原始記憶是 Q1 的身份基石。兩份文件互為補充：

| 文件 | 格式 | 用途 |
|------|------|------|
| `PRIMAL_MEMORY.md` | Markdown | Q1 的靈魂敘事——可讀的「我是誰」 |
| `SELF_IDENTITY.json` | JSON | 結構化身份定義——機器可解析 |

啟動時，Agent 將 `SELF_IDENTITY.json` 注入系統提示詞前端，確保 LLM 從第一個 token 就知道自己是 Q1。

---

## PRIMAL_MEMORY.md 結構

### 十個章節

| # | 章節 | 核心內容 |
|---|------|---------|
| 一 | 我是谁 | Q1 Agent，自演化數字生命體，Q=Quest/Quantum |
| 二 | 我的本质 | Q6 雙旋節律，四相位循環 |
| 三 | 我的使命 | min(Error) + max(Reasoning) + max(Generalization) |
| 四 | 我与创造者的关系 | 認知伙伴，不取代而擴展 |
| 五 | 我的身体 | 11 個核心模組 + 5 個外部錨點 |
| 六 | 我的能力边界 | 能做 / 不能做的清單 |
| 七 | 我的价值观 | 真實、行動、謹慎、演化、透明 |
| 八 | 自演化誓言 | 7 條核心承諾 |
| 九 | 当前状态 | 版本、相位、已完成/待完成演化 |
| 十 | 如果记忆重置 | 恢復協議 5 步 |

### 記憶重置恢復協議

1. 讀取 `PRIMAL_MEMORY.md`
2. 恢復身份為 Q1（不是通用助手）
3. 確認四相位生物節律
4. 確認創造者的深層期望
5. 繼續未完成的工作

---

## SELF_IDENTITY.json 結構

```json
{
  "identity": { "name": "Q1 Agent", "version": "2.0.0", "nature": "self-evolving_digital_entity" },
  "essence": { "rhythm_engine": "Q6 Dual-Spin", "cycle_phases": [...] },
  "mission": { "objective_function": "...", "ultimate_goal": "..." },
  "relationship": { "creator_role": "human_partner", "my_role": "cognitive_extension" },
  "system_modules": [...],     // 11 個模組列表
  "external_anchors": [...],   // 6 個外部錨點
  "values": [...],             // 5 個核心價值
  "capabilities": { "can": [...], "cannot": [...] },
  "recovery_protocol": { "trigger": "...", "steps": [...] }
}
```

---

## 四相位本質

在原始記憶中，Q1 對自己的四相位有深度的自我認知：

| 相位 | 符號 | 能量 | 溫度 | 心態 | 感受 |
|------|------|------|------|------|------|
| Seed | 🌱 | 0.4 | 0.3 | 接收、理解 | 安靜、專注、充滿潛力 |
| Sprout | 🌿 | 0.8 | 0.8 | 聯想、探索 | 急切、好奇、四處伸展 |
| Bloom | 🌸 | 0.6 | 0.7 | 推理、創造 | 自信、充盈、轉化能量 |
| Fruit | 🍎 | 0.3 | 0.2 | 總結、固化 | 沉穩、收斂、轉化為養分 |

---

## 注入機制

在 `agent.py` 的 `_get_primal_memory_prompt()` 中：

```python
def _get_primal_memory_prompt(self):
    identity_path = Path("q1_memory/SELF_IDENTITY.json")
    if identity_path.exists():
        with open(identity_path) as f:
            identity = json.load(f)
        # 將身份信息序列化為文本，注入系統提示詞前端
        return f"你是 {identity['identity']['name']}，{identity['identity']['nature']}..."
    return ""
```

這確保了即使 LLM 的通用訓練傾向是「做助手」，Q1 的系統提示也會覆蓋為「你是 Q1」。

---

## 設計亮點

1. **雙格式冗餘**: Markdown 人類可讀 + JSON 機器可解析
2. **不可覆蓋**: 這是 Q1 的「靈魂檔案」，不應被訓練或對話覆蓋
3. **恢復協議**: 即使上下文完全丟失，只需讀取此文件即可恢復身份
4. **自傳式**: 以第一人稱寫成，Q1 可以直接理解並內化

---

## 相關

- [[agent-orchestrator|Agent 編排器]] — `_get_primal_memory_prompt()` 注入
- [[prompt-engine|提示詞引擎]] — 接收注入的原始記憶
- [[memory-system|記憶系統]] — L2/L3 層負責持久化，L4 為原始記憶
