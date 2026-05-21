"""
ClawOS Phase Guidance v3.0
===========================

相位行為引導 - 不直接控制行為，而是注入權重。

這個模塊的設計哲學：
- Rhythm 層提供信號（卦象、相位、能量）
- Identity/Decision 層做最終決定
- 但 Identity/Decision 受 Rhythm 調制的「傾向」影響

相位不是命令，而是「建議」。

Author: Claw
Version: 3.0.0
"""

import logging
from dataclasses import dataclass
from typing import Dict, Any

logger = logging.getLogger("claw.rhythm.guidance")


@dataclass
class PhaseBehaviorWeights:
    """相位行為權重"""
    exploration: float        # 0.0-1.0：探索傾向
    precision: float          # 0.0-1.0：精確性傾向
    verbosity: float          # 0.0-1.0：表達冗長度
    tool_usage: float         # 0.0-1.0：工具使用傾向
    parallelism: float        # 0.0-1.0：並行執行傾向
    risk_taking: float        # 0.0-1.0：風險接受度
    
    def to_dict(self) -> Dict[str, float]:
        """轉換為字典"""
        return {
            "exploration": self.exploration,
            "precision": self.precision,
            "verbosity": self.verbosity,
            "tool_usage": self.tool_usage,
            "parallelism": self.parallelism,
            "risk_taking": self.risk_taking,
        }


class PhaseGuidance:
    """
    相位行為引導器。
    
    根據當前相位，生成「行為建議權重」。
    這些權重被注入到 Identity 層和 Decision 層，
    但 Identity/Decision 層保留最終決策權。
    """
    
    # 各相位的行為權重配置
    PHASE_BEHAVIOR_WEIGHTS = {
        "seed": PhaseBehaviorWeights(
            exploration=0.3,      # 低探索：播種期 focus 在規劃
            precision=0.8,        # 高精確：需要仔細思考
            verbosity=0.4,        # 低輸出：內省階段
            tool_usage=0.5,       # 中等工具：主要做信息收集
            parallelism=0.2,      # 低並行：順序思考
            risk_taking=0.3,      # 低風險：謹慎評估
        ),
        
        "sprout": PhaseBehaviorWeights(
            exploration=0.9,      # 高探索：試驗和嘗試
            precision=0.5,        # 中等精確：速度 > 完美
            verbosity=0.7,        # 中高輸出：分享發現
            tool_usage=0.8,       # 高工具：積極使用工具
            parallelism=0.8,      # 高並行：並行試驗
            risk_taking=0.7,      # 中高風險：接受失敗學習
        ),
        
        "bloom": PhaseBehaviorWeights(
            exploration=0.6,      # 中等探索：聚焦在執行
            precision=0.6,        # 中等精確：平衡效率和質量
            verbosity=0.9,        # 高輸出：表達和展示
            tool_usage=0.6,       # 中等工具：有選擇性使用
            parallelism=0.7,      # 中高並行：多線程執行
            risk_taking=0.5,      # 中等風險：平衡
        ),
        
        "fruit": PhaseBehaviorWeights(
            exploration=0.2,      # 低探索：收斂和完成
            precision=0.9,        # 高精確：確保正確性
            verbosity=0.5,        # 中低輸出：簡潔總結
            tool_usage=0.3,       # 低工具：最小必要工具
            parallelism=0.2,      # 低並行：順序整理
            risk_taking=0.2,      # 低風險：保守完成
        ),
    }
    
    # 相位內推薦的活動
    PHASE_RECOMMENDED_ACTIVITIES = {
        "seed": [
            "self-diagnosis",       # 自我診斷
            "memory-review",        # 記憶回顧
            "pattern-analysis",     # 模式分析
            "planning",            # 計劃制定
            "risk-assessment",     # 風險評估
        ],
        
        "sprout": [
            "research",            # 研究
            "prototyping",         # 原型設計
            "experimentation",     # 實驗
            "exploration",         # 探索
            "quick-iteration",     # 快速迭代
        ],
        
        "bloom": [
            "execution",           # 執行
            "generation",          # 生成
            "creation",            # 創造
            "implementation",      # 實現
            "refinement",          # 精細化
        ],
        
        "fruit": [
            "consolidation",       # 鞏固
            "documentation",       # 文檔化
            "summary",            # 總結
            "reflection",         # 反思
            "preparation-for-next", # 為下一步準備
        ],
    }
    
    # 相位 → 計劃風格
    PHASE_PLANNING_STYLES = {
        "seed": {
            "max_parallelism": 1,        # 順序規劃
            "exploration_budget": 0.2,   # 低探索預算
            "depth_focus": "deep",       # 深入分析
            "branching_factor": 2,       # 低分支
        },
        "sprout": {
            "max_parallelism": 4,        # 高並行
            "exploration_budget": 0.8,   # 高探索預算
            "depth_focus": "broad",      # 廣泛探索
            "branching_factor": 6,       # 高分支
        },
        "bloom": {
            "max_parallelism": 3,        # 中等並行
            "exploration_budget": 0.5,   # 中等探索
            "depth_focus": "balanced",   # 平衡
            "branching_factor": 3,       # 中等分支
        },
        "fruit": {
            "max_parallelism": 1,        # 順序執行
            "exploration_budget": 0.1,   # 極低探索
            "depth_focus": "narrow",     # 窄聚焦
            "branching_factor": 1,       # 無分支
        },
    }
    
    def __init__(self):
        logger.info("[PhaseGuidance] 相位行為引導器初始化完成")
    
    def get_behavior_weights(self, phase: str) -> PhaseBehaviorWeights:
        """
        根據相位獲取行為權重。
        
        Args:
            phase: 相位字符串 ('seed', 'sprout', 'bloom', 'fruit')
        
        Returns:
            PhaseBehaviorWeights 對象
        """
        if phase not in self.PHASE_BEHAVIOR_WEIGHTS:
            logger.warning(f"[PhaseGuidance] 未知相位: {phase}，使用默認")
            phase = "seed"
        
        return self.PHASE_BEHAVIOR_WEIGHTS[phase]
    
    def get_recommended_activities(self, phase: str) -> list:
        """
        根據相位獲取推薦活動。
        
        Args:
            phase: 相位字符串
        
        Returns:
            推薦活動列表
        """
        return self.PHASE_RECOMMENDED_ACTIVITIES.get(phase, [])
    
    def get_planning_style(self, phase: str) -> Dict[str, Any]:
        """
        根據相位獲取計劃風格。
        
        Args:
            phase: 相位字符串
        
        Returns:
            計劃風格配置字典
        """
        return self.PHASE_PLANNING_STYLES.get(phase, self.PHASE_PLANNING_STYLES["seed"])
    
    def blend_weights(self, 
                     phase_weights: PhaseBehaviorWeights,
                     identity_bias: Dict[str, float]) -> Dict[str, float]:
        """
        將相位權重與 Identity 層的偏好混合。
        
        這是整合層之間權重的關鍵方法。
        不是簡單平均，而是有優先級的混合。
        
        Args:
            phase_weights: 相位行為權重
            identity_bias: Identity 層的權重偏差
        
        Returns:
            混合後的行為權重
        """
        blended = {}
        
        # 混合策略：
        # - 相位權重作為基線（60%）
        # - Identity 偏好作為調整（40%）
        phase_dict = phase_weights.to_dict()
        
        for key in phase_dict:
            phase_val = phase_dict[key]
            identity_val = identity_bias.get(key, 0.5)
            
            # 0.6 × 相位 + 0.4 × Identity
            blended[key] = 0.6 * phase_val + 0.4 * identity_val
        
        return blended
    
    def adjust_for_energy(self,
                         behavior_weights: Dict[str, float],
                         energy: float) -> Dict[str, float]:
        """
        根據能量狀態調整行為權重。
        
        能量低時：降低探索和風險
        能量高時：增加探索和冒險
        
        Args:
            behavior_weights: 原始行為權重
            energy: 能量值 [0, 1]
        
        Returns:
            調整後的行為權重
        """
        adjusted = behavior_weights.copy()
        
        # 能量到調整因子的映射
        energy_factor = (energy - 0.5) * 2  # [-1, 1]
        
        # 調整各項
        adjusted["exploration"] = max(0.0, min(1.0,
            adjusted.get("exploration", 0.5) + energy_factor * 0.3))
        adjusted["risk_taking"] = max(0.0, min(1.0,
            adjusted.get("risk_taking", 0.5) + energy_factor * 0.2))
        adjusted["verbosity"] = max(0.0, min(1.0,
            adjusted.get("verbosity", 0.5) + energy_factor * 0.1))
        
        # 精確性與探索反向相關
        if energy_factor > 0:
            adjusted["precision"] = max(0.0, min(1.0,
                adjusted.get("precision", 0.5) - energy_factor * 0.2))
        
        return adjusted
    
    def get_guidance_summary(self, phase: str, energy: float) -> str:
        """
        獲取易讀的指導總結。
        
        Args:
            phase: 相位
            energy: 能量值
        
        Returns:
            指導文本
        """
        weights = self.get_behavior_weights(phase)
        activities = self.get_recommended_activities(phase)
        
        energy_desc = "高能量" if energy > 0.7 else ("中能量" if energy > 0.4 else "低能量")
        
        summary = (
            f"相位：{phase} | 能量：{energy_desc} ({energy:.2f})\n"
            f"建議行為：探索={weights.exploration:.1f}, "
            f"精確={weights.precision:.1f}, "
            f"表達={weights.verbosity:.1f}\n"
            f"推薦活動：{', '.join(activities[:3])}"
        )
        
        return summary
