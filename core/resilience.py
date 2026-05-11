# -*- coding: utf-8 -*-
"""
Q1 韌性引擎 (Resilience Engine) —— 試錯·修正·再嘗試
========================================================

當工具執行失敗時，韌性引擎負責：
1. 錯誤分類 —— 識別失敗根因
2. 自動修正 —— 無需 LLM 介入的快速修復
3. 策略回報 —— 把修正過程記錄下來供 LLM 學習

Author: Claw
Version: 1.0.0
"""

import re
import logging
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger("q1.resilience")


class ErrorCategory(Enum):
    """錯誤分類"""
    FILE_NOT_FOUND = "file_not_found"      # 文件不存在
    PATH_INVALID = "path_invalid"          # 路徑格式錯誤
    NETWORK_TIMEOUT = "network_timeout"    # 網路超時
    NETWORK_ERROR = "network_error"        # 網路錯誤（DNS、404 等）
    PARAM_MISSING = "param_missing"        # 缺少必要參數
    PARAM_INVALID = "param_invalid"        # 參數值無效
    PERMISSION_DENIED = "permission_denied"  # 權限不足
    COMMAND_FAILED = "command_failed"      # shell 命令失敗
    UNKNOWN = "unknown"                    # 未知錯誤


@dataclass
class RecoveryAction:
    """修正動作"""
    category: ErrorCategory
    original_call: Dict[str, Any]          # 原始工具調用
    recovered_call: Optional[Dict[str, Any]]  # 修正後的工具調用
    strategy: str                          # 修正策略描述
    confidence: float                      # 信心度 0-1
    requires_llm: bool = False             # 是否需要 LLM 重新決策


class ResilienceEngine:
    """
    Q1 韌性引擎

    讓 Q1 具備「試錯 → 分析 → 修正 → 再嘗試」的自主能力。
    """

    def __init__(self, toolbox=None):
        self.toolbox = toolbox
        self.stats = {
            "total_failures": 0,
            "auto_recovered": 0,
            "recovery_failed": 0,
            "by_category": {cat.value: 0 for cat in ErrorCategory},
        }
        # 錯誤模式 → 分類 映射表
        self._error_patterns = self._build_error_patterns()

    def _build_error_patterns(self) -> List[tuple]:
        """構建錯誤模式匹配表"""
        return [
            # FILE_NOT_FOUND
            (ErrorCategory.FILE_NOT_FOUND, [
                r"no such file", r"找不到.*文件", r"文件不存在",
                r"file not found", r"path does not exist",
                r"無法找到", r"cannot find",
            ]),
            # PATH_INVALID
            (ErrorCategory.PATH_INVALID, [
                r"invalid path", r"路徑無效", r"path error",
                r"not a valid path", r"illegal path",
            ]),
            # NETWORK_TIMEOUT
            (ErrorCategory.NETWORK_TIMEOUT, [
                r"timeout", r"超時", r"timed out",
                r"connection timed out", r"read timeout",
            ]),
            # NETWORK_ERROR
            (ErrorCategory.NETWORK_ERROR, [
                r"connection error", r"network error", r"dns",
                r"404", r"403", r"500", r"502", r"503",
                r"無法連接", r"連接失敗", r"網路錯誤",
            ]),
            # PARAM_MISSING
            (ErrorCategory.PARAM_MISSING, [
                r"missing.*required", r"缺少.*參數", r"required parameter",
                r"missing argument", r"argument required",
            ]),
            # PARAM_INVALID
            (ErrorCategory.PARAM_INVALID, [
                r"invalid parameter", r"參數無效", r"bad argument",
                r"invalid value", r"type error",
            ]),
            # PERMISSION_DENIED
            (ErrorCategory.PERMISSION_DENIED, [
                r"permission denied", r"權限不足", r"access denied",
                r"unauthorized", r"拒絕訪問",
            ]),
            # COMMAND_FAILED
            (ErrorCategory.COMMAND_FAILED, [
                r"command failed", r"命令失敗", r"exit code",
                r"returned non-zero", r"execution failed",
            ]),
        ]

    def classify_error(self, tool_name: str, error_msg: str) -> ErrorCategory:
        """根據錯誤信息分類"""
        error_lower = error_msg.lower()
        for category, patterns in self._error_patterns:
            for pattern in patterns:
                if re.search(pattern, error_lower):
                    return category
        return ErrorCategory.UNKNOWN

    def attempt_recovery(
        self,
        tool_name: str,
        tool_params: Dict[str, Any],
        error_msg: str,
        phase: str
    ) -> RecoveryAction:
        """
        嘗試自動修正工具調用。

        Returns:
            RecoveryAction: 包含修正策略和（可能的）修正後調用
        """
        self.stats["total_failures"] += 1
        category = self.classify_error(tool_name, error_msg)
        self.stats["by_category"][category.value] += 1

        original_call = {"name": tool_name, "params": tool_params.copy()}

        # ── 針對不同錯誤類型的自動修正策略 ──

        if category == ErrorCategory.FILE_NOT_FOUND and tool_name in ("file_reader", "file_writer"):
            recovered = self._recover_file_not_found(tool_name, tool_params, error_msg)
            if recovered:
                self.stats["auto_recovered"] += 1
                return RecoveryAction(
                    category=category,
                    original_call=original_call,
                    recovered_call=recovered,
                    strategy="文件不存在 → 嘗試查找同目錄下相似文件",
                    confidence=0.7,
                    requires_llm=False,
                )

        if category == ErrorCategory.PATH_INVALID and tool_name in ("file_reader", "file_writer", "list_dir"):
            recovered = self._recover_path_invalid(tool_name, tool_params)
            if recovered:
                self.stats["auto_recovered"] += 1
                return RecoveryAction(
                    category=category,
                    original_call=original_call,
                    recovered_call=recovered,
                    strategy="路徑無效 → 嘗試轉換為絕對路徑",
                    confidence=0.6,
                    requires_llm=False,
                )

        if category == ErrorCategory.NETWORK_TIMEOUT and tool_name in ("web_fetch", "web_search"):
            recovered = self._recover_network_timeout(tool_name, tool_params)
            if recovered:
                self.stats["auto_recovered"] += 1
                return RecoveryAction(
                    category=category,
                    original_call=original_call,
                    recovered_call=recovered,
                    strategy="網路超時 → 縮減請求範圍或更換來源",
                    confidence=0.5,
                    requires_llm=False,
                )

        if category == ErrorCategory.PARAM_MISSING:
            recovered = self._recover_param_missing(tool_name, tool_params, error_msg)
            if recovered:
                self.stats["auto_recovered"] += 1
                return RecoveryAction(
                    category=category,
                    original_call=original_call,
                    recovered_call=recovered,
                    strategy="缺少參數 → 嘗試使用默認值填充",
                    confidence=0.6,
                    requires_llm=False,
                )

        if category == ErrorCategory.COMMAND_FAILED and tool_name == "shell":
            # shell 命令失敗通常需要 LLM 重新決策
            self.stats["recovery_failed"] += 1
            return RecoveryAction(
                category=category,
                original_call=original_call,
                recovered_call=None,
                strategy="shell 命令失敗 → 需要分析錯誤輸出後重新決策",
                confidence=0.3,
                requires_llm=True,
            )

        # 無法自動修正，交給 LLM
        self.stats["recovery_failed"] += 1
        return RecoveryAction(
            category=category,
            original_call=original_call,
            recovered_call=None,
            strategy=f"無法自動修正（{category.value}）→ 需要 LLM 重新決策",
            confidence=0.0,
            requires_llm=True,
        )

    def _recover_file_not_found(
        self, tool_name: str, tool_params: Dict[str, Any], error_msg: str
    ) -> Optional[Dict[str, Any]]:
        """文件不存在 → 嘗試在同目錄查找相似文件"""
        from pathlib import Path
        path = tool_params.get("path", "")
        if not path:
            return None

        p = Path(path)
        if p.exists():
            return None  # 文件其實存在，可能是其他錯誤

        # 嘗試查找同目錄下的文件
        parent = p.parent
        if parent.exists():
            try:
                files = list(parent.iterdir())
                if files:
                    # 找最相似的名字
                    target_name = p.name.lower()
                    best_match = None
                    best_score = 0
                    for f in files:
                        fname = f.name.lower()
                        # 簡單的相似度：共同前綴長度
                        score = sum(1 for a, b in zip(target_name, fname) if a == b)
                        if score > best_score:
                            best_score = score
                            best_match = f

                    if best_match and best_score >= 2:
                        recovered = tool_params.copy()
                        recovered["path"] = str(best_match)
                        logger.info(f"[Resilience] 文件不存在修正: {path} -> {best_match}")
                        return recovered
            except Exception as e:
                logger.warning(f"[Resilience] 查找相似文件失敗: {e}")

        return None

    def _recover_path_invalid(
        self, tool_name: str, tool_params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """路徑無效 → 嘗試轉換為絕對路徑"""
        from pathlib import Path
        import os
        path = tool_params.get("path", "")
        if not path:
            return None

        # 如果是相對路徑，嘗試轉為絕對路徑
        if not os.path.isabs(path):
            abs_path = os.path.abspath(path)
            if Path(abs_path).exists() or Path(abs_path).parent.exists():
                recovered = tool_params.copy()
                recovered["path"] = abs_path
                logger.info(f"[Resilience] 路徑修正: {path} -> {abs_path}")
                return recovered

        # 嘗試在當前工作目錄下查找
        cwd = os.getcwd()
        candidate = os.path.join(cwd, path)
        if Path(candidate).exists():
            recovered = tool_params.copy()
            recovered["path"] = candidate
            logger.info(f"[Resilience] 路徑修正: {path} -> {candidate}")
            return recovered

        return None

    def _recover_network_timeout(
        self, tool_name: str, tool_params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """網路超時 → 縮減請求範圍"""
        if tool_name == "web_fetch":
            recovered = tool_params.copy()
            # 縮減 max_length
            current_max = recovered.get("max_length", 10000)
            recovered["max_length"] = min(current_max, 3000)
            logger.info(f"[Resilience] 網路超時修正: max_length {current_max} -> 3000")
            return recovered

        if tool_name == "web_search":
            recovered = tool_params.copy()
            # 縮減結果數量
            current_max = recovered.get("max_results", 8)
            recovered["max_results"] = min(current_max, 3)
            logger.info(f"[Resilience] 網路超時修正: max_results {current_max} -> 3")
            return recovered

        return None

    def _recover_param_missing(
        self, tool_name: str, tool_params: Dict[str, Any], error_msg: str
    ) -> Optional[Dict[str, Any]]:
        """缺少參數 → 嘗試使用默認值填充"""
        recovered = tool_params.copy()

        # 根據工具名稱補充常見缺失參數
        defaults = {
            "web_search": {"max_results": 5},
            "web_fetch": {"max_length": 5000},
            "file_reader": {"limit": 1000},
            "shell": {"timeout": 30},
        }

        if tool_name in defaults:
            for key, default_val in defaults[tool_name].items():
                if key not in recovered:
                    recovered[key] = default_val
                    logger.info(f"[Resilience] 參數補充: {tool_name}.{key} = {default_val}")

        # 檢查是否所有缺失參數都已補充
        missing_in_error = re.findall(r"missing.*['\"](\w+)['\"]|['\"](\w+)['\"].*required", error_msg.lower())
        for groups in missing_in_error:
            param_name = groups[0] or groups[1]
            if param_name and param_name not in recovered:
                # 還有缺失的參數無法自動補充
                return None

        return recovered

    def format_recovery_hint(self, action: RecoveryAction) -> str:
        """將修正過程格式化為提示信息，供 LLM 學習"""
        lines = [
            f"[系統試錯報告]",
            f"  原始調用: {action.original_call['name']}({action.original_call['params']})",
            f"  錯誤類型: {action.category.value}",
            f"  修正策略: {action.strategy}",
        ]
        if action.recovered_call:
            lines.append(f"  自動修正: {action.recovered_call['name']}({action.recovered_call['params']})")
            lines.append(f"  修正結果: 已自動重試")
        else:
            lines.append(f"  修正結果: 需要你的決策")
        return "\n".join(lines)

    def get_stats(self) -> Dict[str, Any]:
        """獲取韌性引擎統計"""
        total = self.stats["total_failures"]
        return {
            **self.stats,
            "recovery_rate": self.stats["auto_recovered"] / total if total > 0 else 0.0,
        }
