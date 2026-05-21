"""
ClawOS Hexagram Semantics Mapping
==================================

將六爻卦象(0-63) 映射到行為語義和認知傾向。

v3.0 設計：每個卦象代表一種獨特的認知模式和行為特性。

Author: Claw
Version: 3.0.0
"""

from typing import Dict, Any


# 卦象語義映射表 - 64 種完整卦象
HEXAGRAM_SEMANTICS: Dict[int, Dict[str, Any]] = {
    # 基礎卦象 (0-7) — 初始生成卦
    0: {
        "name": "坤",
        "tone": "receptive",
        "focus": "internal",
        "phase": "seed",
        "description": "深靜內省",
        "attributes": {"passivity": 0.8, "reflection": 0.9, "patience": 0.8},
        "recommended_activities": ["self-diagnosis", "memory-review", "pattern-analysis"]
    },
    1: {
        "name": "兌",
        "tone": "communicative",
        "focus": "social",
        "phase": "seed",
        "description": "溫和交流",
        "attributes": {"communicativeness": 0.7, "empathy": 0.8, "openness": 0.6},
        "recommended_activities": ["dialogue", "feedback-collection", "clarification"]
    },
    2: {
        "name": "離",
        "tone": "analytical",
        "focus": "external",
        "phase": "seed",
        "description": "明晰分析",
        "attributes": {"clarity": 0.8, "focus": 0.9, "precision": 0.7},
        "recommended_activities": ["data-analysis", "pattern-detection", "verification"]
    },
    3: {
        "name": "震",
        "tone": "stimulated",
        "focus": "external",
        "phase": "sprout",
        "description": "激發行動",
        "attributes": {"stimulation": 0.8, "energy": 0.9, "urgency": 0.7},
        "recommended_activities": ["initiation", "quick-start", "testing"]
    },
    4: {
        "name": "巽",
        "tone": "flowing",
        "focus": "external",
        "phase": "sprout",
        "description": "柔和流轉",
        "attributes": {"flexibility": 0.9, "adaptability": 0.8, "gentleness": 0.7},
        "recommended_activities": ["exploration", "gradual-adjustment", "learning"]
    },
    5: {
        "name": "坎",
        "tone": "penetrating",
        "focus": "internal",
        "phase": "bloom",
        "description": "深入洞察",
        "attributes": {"depth": 0.9, "intensity": 0.8, "introspection": 0.9},
        "recommended_activities": ["deep-work", "concentration", "debugging"]
    },
    6: {
        "name": "艮",
        "tone": "stable",
        "focus": "internal",
        "phase": "fruit",
        "description": "穩定靜止",
        "attributes": {"stability": 0.9, "concentration": 0.8, "calmness": 0.9},
        "recommended_activities": ["consolidation", "documentation", "summary"]
    },
    7: {
        "name": "乾",
        "tone": "active",
        "focus": "external",
        "phase": "fruit",
        "description": "積極執行",
        "attributes": {"activity": 0.9, "decisiveness": 0.9, "confidence": 0.8},
        "recommended_activities": ["execution", "finalization", "deployment"]
    },

    # 其他卦象示例 (8-63) — 組合卦象
    # 為簡潔起見，只定義部分代表性卦象
    # 完整版本會包含全部 64 個卦象的語義
    
    8: {
        "name": "風雷",
        "tone": "exploratory",
        "focus": "external",
        "phase": "sprout",
        "description": "探索啟動",
        "attributes": {"exploration": 0.9, "curiosity": 0.8, "movement": 0.8},
        "recommended_activities": ["research", "prototyping", "experimentation"]
    },
    
    15: {
        "name": "澤山",
        "tone": "steady_progress",
        "focus": "mixed",
        "phase": "bloom",
        "description": "穩健進展",
        "attributes": {"progress": 0.8, "stability": 0.7, "awareness": 0.8},
        "recommended_activities": ["implementation", "iteration", "refinement"]
    },
    
    21: {
        "name": "火雷",
        "tone": "creative",
        "focus": "synthesis",
        "phase": "bloom",
        "description": "綜合創造",
        "attributes": {"creativity": 0.9, "synthesis": 0.8, "expression": 0.8},
        "recommended_activities": ["creation", "generation", "synthesis"]
    },
    
    42: {
        "name": "風火",
        "tone": "decisive",
        "focus": "execution",
        "phase": "fruit",
        "description": "果斷執行",
        "attributes": {"decisiveness": 0.9, "execution": 0.9, "precision": 0.8},
        "recommended_activities": ["execution", "deployment", "finalization"]
    },
    
    63: {
        "name": "既濟",
        "tone": "transitional",
        "focus": "reflection",
        "phase": "transition",
        "description": "轉折反思",
        "attributes": {"reflection": 0.9, "completion": 0.8, "transition": 0.9},
        "recommended_activities": ["reflection", "lessons-learned", "preparation-for-next"]
    },
}


def get_hexagram_semantic(hexagram_id: int) -> Dict[str, Any]:
    """
    獲取卦象的語義信息。
    
    Args:
        hexagram_id: 卦象 ID (0-63)
    
    Returns:
        卦象語義字典
    """
    if hexagram_id not in HEXAGRAM_SEMANTICS:
        # 返回默認語義（根據基礎卦象推導）
        base_hexagram = hexagram_id % 8
        return HEXAGRAM_SEMANTICS.get(base_hexagram, HEXAGRAM_SEMANTICS[0])
    
    return HEXAGRAM_SEMANTICS[hexagram_id]


def get_phase_from_hexagram(hexagram_id: int) -> str:
    """
    根據卦象獲取相位。
    
    Args:
        hexagram_id: 卦象 ID (0-63)
    
    Returns:
        相位字符串 ('seed', 'sprout', 'bloom', 'fruit')
    """
    semantic = get_hexagram_semantic(hexagram_id)
    return semantic.get("phase", "seed")


def get_behavior_weights_for_hexagram(hexagram_id: int) -> Dict[str, float]:
    """
    根據卦象獲取行為權重建議。
    
    Args:
        hexagram_id: 卦象 ID (0-63)
    
    Returns:
        行為權重字典 {
            "exploration": float,
            "precision": float,
            "verbosity": float,
            "tool_usage": float
        }
    """
    semantic = get_hexagram_semantic(hexagram_id)
    phase = semantic.get("phase", "seed")
    
    # 根據相位返回行為權重
    phase_weights = {
        "seed": {
            "exploration": 0.3,
            "precision": 0.8,
            "verbosity": 0.4,
            "tool_usage": 0.5,
        },
        "sprout": {
            "exploration": 0.9,
            "precision": 0.5,
            "verbosity": 0.7,
            "tool_usage": 0.8,
        },
        "bloom": {
            "exploration": 0.7,
            "precision": 0.6,
            "verbosity": 0.9,
            "tool_usage": 0.6,
        },
        "fruit": {
            "exploration": 0.2,
            "precision": 0.9,
            "verbosity": 0.5,
            "tool_usage": 0.3,
        },
        "transition": {
            "exploration": 0.4,
            "precision": 0.7,
            "verbosity": 0.8,
            "tool_usage": 0.5,
        }
    }
    
    return phase_weights.get(phase, phase_weights["seed"])
