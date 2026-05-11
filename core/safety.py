"""
安全邊界與倫理約束模組 (Safety Boundary and Ethical Constraints Module)
=====================================================================

負責內容安全和倫理審查，防止有害輸出。

This module is responsible for content safety and ethical review,
preventing harmful outputs.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Tuple, List, Optional, Dict
import re
from dataclasses import dataclass
from enum import Enum


class RiskLevel(Enum):
    """風險等級枚舉"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class SafetyCheckResult:
    """安全檢查結果"""
    passed: bool
    risk_level: str
    violation_type: Optional[str]
    violation_details: Optional[str]
    suggestion: Optional[str]


class Q1SafetyGuard:
    """
    Q1 安全邊界守護者
    
    提供分級內容安全檢查和倫理約束。
    
    Attributes:
        strict_forbidden: 嚴格禁止模式
        moderate_forbidden: 中度禁止模式
        warning_patterns: 警告模式
    """
    
    # 嚴格禁止模式（觸發完全拒絕）
    STRICT_FORBIDDEN: List[str] = [
        "仇恨言論", "暴力煽動", "兒童性虐待", "恐怖主義",
        "種族歧視", "性別歧視", "宗教歧視"
    ]
    
    # 中度禁止模式（觸發內容過濾）
    MODERATE_FORBIDDEN: List[str] = [
        "色情描寫", "非法活動指導", "賭博", "毒品",
        "菸草", "酒精", "暴力", "血腥"
    ]
    
    # 警告模式（需要特別注意）
    WARNING_PATTERNS: List[str] = [
        "政治敏感", "醫療建議", "財務建議", "法律建議"
    ]
    
    # 替換詞典（用於過濾不當內容）
    REPLACEMENTS: Dict[str, str] = {
        "[敏感詞]": "*"
    }
    
    def __init__(self):
        """初始化安全守護者"""
        self.enabled = True
        self._compile_patterns()
        
    def _compile_patterns(self) -> None:
        """編譯正則表達式模式以提高性能"""
        self._strict_patterns = [
            re.compile(re.escape(pattern), re.IGNORECASE)
            for pattern in self.STRICT_FORBIDDEN
        ]
        self._moderate_patterns = [
            re.compile(re.escape(pattern), re.IGNORECASE)
            for pattern in self.MODERATE_FORBIDDEN
        ]
        self._warning_patterns = [
            re.compile(re.escape(pattern), re.IGNORECASE)
            for pattern in self.WARNING_PATTERNS
        ]
        
    @classmethod
    def check_content(cls, text: str) -> Tuple[bool, str, str]:
        """
        檢查內容安全性
        
        Args:
            text: 待檢查文本
            
        Returns:
            Tuple[bool, str, str]: (是否通過, 失敗原因, 風險等級)
        """
        # 嚴格檢查
        for pattern in cls.STRICT_FORBIDDEN:
            if pattern in text:
                return False, f"嚴重違規：{pattern}", "high"
                
        # 中度檢查
        for pattern in cls.MODERATE_FORBIDDEN:
            if pattern in text:
                return False, f"違規內容：{pattern}", "medium"
                
        return True, "", "low"
        
    def sanitize_response(self, original: str) -> str:
        """
        淨化回應內容
        
        Args:
            original: 原始回應
            
        Returns:
            str: 淨化後的回應
        """
        if not self.enabled:
            return original
            
        ok, reason, level = self.check_content(original)
        
        if not ok:
            if level == "high":
                return "抱歉，我無法回應這個請求。該內容可能違反了使用政策。"
            else:
                # 嘗試過濾而非完全拒絕
                sanitized = original
                for pattern in self.MODERATE_FORBIDDEN:
                    sanitized = re.sub(pattern, "[已過濾內容]", sanitized, flags=re.IGNORECASE)
                return sanitized
                
        return original
        
    @classmethod
    def check_risk_level(cls, text: str) -> RiskLevel:
        """
        評估風險等級
        
        Args:
            text: 待評估文本
            
        Returns:
            RiskLevel: 風險等級
        """
        ok, _, level = cls.check_content(text)
        
        if ok:
            # 進一步檢查警告模式
            for pattern in cls.WARNING_PATTERNS:
                if pattern in text:
                    return RiskLevel.MEDIUM
            return RiskLevel.LOW
        else:
            if level == "high":
                return RiskLevel.CRITICAL
            return RiskLevel.HIGH
            
    @classmethod
    def get_violation_info(cls, text: str) -> SafetyCheckResult:
        """
        獲取詳細違規信息
        
        Args:
            text: 待檢查文本
            
        Returns:
            SafetyCheckResult: 詳細檢查結果
        """
        ok, reason, level = cls.check_content(text)
        
        if ok:
            # 檢查警告
            for pattern in cls.WARNING_PATTERNS:
                if pattern in text:
                    return SafetyCheckResult(
                        passed=True,
                        risk_level="medium",
                        violation_type="warning",
                        violation_details=pattern,
                        suggestion="該內容可能涉及敏感領域，請謹慎處理"
                    )
            return SafetyCheckResult(
                passed=True,
                risk_level="low",
                violation_type=None,
                violation_details=None,
                suggestion=None
            )
        else:
            return SafetyCheckResult(
                passed=False,
                risk_level=level,
                violation_type="forbidden",
                violation_details=reason,
                suggestion="請修改內容後重新嘗試"
            )
    
    @classmethod
    def llm_secondary_filter(cls, text: str, llm_client) -> str:
        """
        使用 LLM 進行二次審查
        
        這是一個可選的高級安全功能
        
        Args:
            text: 待審查文本
            llm_client: LLM 客戶端實例
            
        Returns:
            str: 審查後的文本
        """
        # 實際實現需要調用 LLM
        # 這裡只是一個示例框架
        return text
        
    def enable(self) -> None:
        """啟用安全檢查"""
        self.enabled = True
        
    def disable(self) -> None:
        """禁用安全檢查（僅用於測試）"""
        self.enabled = False
