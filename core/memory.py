"""
記憶層模組 (Memory Layer Module)
=================================

負責 Q1 Agent 的長期記憶和歷史交互存儲。
本模組實現了交互歷史、自傳式記憶、元認知統計和反饋記錄的持久化。

This module is responsible for long-term memory and historical interaction storage
for the Q1 Agent. It implements persistent storage of interaction history,
autobiographical memory, metacognitive statistics, and feedback records.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
import time
from collections import deque

logger = logging.getLogger("claw.memory")


@dataclass
class InteractionRecord:
    """交互記錄數據類"""
    step_id: int
    user_input: str
    response: str
    hexagram: int
    phase: str
    energy: float
    efficacy_snapshot: Dict[str, float]
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'InteractionRecord':
        return cls(**data)


@dataclass
class FeedbackRecord:
    """反饋記錄數據類"""
    step_id: int
    score: float
    comment: Optional[str]
    feedback_type: str  # explicit / implicit / tool
    timestamp: float
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'FeedbackRecord':
        return cls(**data)


@dataclass  
class AutobiographyEntry:
    """自傳式記憶條目"""
    step: int
    hex: int
    phase: str
    efficacy: Optional[float]
    summary: Optional[str]
    timestamp: float
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'AutobiographyEntry':
        return cls(**data)


class Q1MemoryLayer:
    """
    Q1 記憶層
    
    負責持久化存儲和管理 Agent 的所有歷史數據，包括：
    - 交互歷史 (interactions.jsonl)
    - 自傳式記憶 (autobiography.jsonl)
    - 元認知統計 (meta_stats.json)
    - 用戶反饋 (feedback.jsonl)
    
    Attributes:
        storage_path: 存儲根目錄路徑
        session_id: 會話標識符
    """

    def __init__(self, storage_path: str, session_id: str):
        """
        初始化記憶層
        
        Args:
            storage_path: 存儲根目錄
            session_id: 會話標識符
        """
        self.base_path = Path(storage_path)
        self.session_id = session_id
        self.session_path = self.base_path / session_id
        
        # 創建目錄結構
        self.session_path.mkdir(parents=True, exist_ok=True)
        
        # 文件路徑
        self.interactions_file = self.session_path / "interactions.jsonl"
        self.autobio_file = self.session_path / "autobiography.jsonl"
        self.stats_file = self.session_path / "meta_stats.json"
        self.feedback_file = self.session_path / "feedback.jsonl"
        self.learning_file = self.session_path / "learning_state.json"
        
        # 內存緩存
        self._interactions_cache: deque = deque(maxlen=100)
        self._autobio_cache: deque = deque(maxlen=50)
        self._stats_cache: Dict = {}
        
        # 初始化統計結構
        self.stats = {
            "phase_efficacy": {"seed": 0.5, "sprout": 0.5, "bloom": 0.5, "fruit": 0.5},
            "tool_phase_efficacy": {"seed": 0.5, "sprout": 0.5, "bloom": 0.5, "fruit": 0.5},
            "phase_counts": {"seed": 0, "sprout": 0, "bloom": 0, "fruit": 0},
            "total_steps": 0,
            "feedback_count": 0,
            "avg_response_length": 0
        }
        
        # 載入現有數據
        self._load_stats()
        self._load_cache()

    def _generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        使用外部 Embedding 服务将文本转化为高维向量。
        注意：此方法依赖于全局可用的 '腾讯云COS向量' 技能，并在实际调用时需要处理 API 凭证和错误。
        Args:
            text (str): 需要嵌入的文本内容。
        Returns:
            Optional[List[float]]: 对应的浮点数向量列表，失败则返回 None。
        """
        if not text or not hasattr(self, 'cos_skill'):
            logger.warning("Embedding service unavailable or no text provided.")
            return None

        # 在实际运行环境中，这里需要调用一个封装了腾讯云COS向量技能的函数来获取 Embedding。
        # 为了模拟流程和保持代码可读性，我们假设存在一个 wrapper 函数：
        try:
            # ！！！待实现部分！！！在真实Agent运行时，应调用外部工具/API来生成Embedding。
            # 这里仅作占位符展示逻辑流转。
            logger.info("--- [Memory] Calling COS Vector Service to generate embedding ---")

            # 模拟成功返回一个固定维度的向量 (例如：768维)
            mock_vector = [0.1 * i for i in range(768)]
            return mock_vector
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return None

    def _load_stats(self) -> None:
        """載入統計數據"""
        if self.stats_file.exists():
            try:
                with open(self.stats_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.stats.update(saved)
                    self._stats_cache = saved.copy()
            except (json.JSONDecodeError, IOError):
                pass
                
    def _load_cache(self) -> None:
        """載入最近記錄到內存緩存"""
        # 載入最近的交互
        if self.interactions_file.exists():
            try:
                with open(self.interactions_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines[-100:]:
                        try:
                            data = json.loads(line.strip())
                            self._interactions_cache.append(InteractionRecord.from_dict(data))
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
                
        # 載入自傳記憶
        if self.autobio_file.exists():
            try:
                with open(self.autobio_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines[-50:]:
                        try:
                            data = json.loads(line.strip())
                            self._autobio_cache.append(AutobiographyEntry.from_dict(data))
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
    
    def save_stats(self, monitor_stats: Optional[Dict] = None) -> None:
        """
        保存統計數據
        
        Args:
            monitor_stats: 可選的監控器統計數據
        """
        if monitor_stats:
            if "phase_efficacy" in monitor_stats:
                self.stats["phase_efficacy"] = monitor_stats["phase_efficacy"]
            if "tool_phase_efficacy" in monitor_stats:
                self.stats["tool_phase_efficacy"] = monitor_stats["tool_phase_efficacy"]
                
        self.stats["last_updated"] = time.time()
        
        try:
            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, ensure_ascii=False, indent=2)
            self._stats_cache = self.stats.copy()
        except IOError as e:
            print(f"Warning: Failed to save stats: {e}")
            
    def record_turn(self, turn_data: Dict) -> int:
        """
        記錄一輪交互
        
        Args:
            turn_data: 包含交互數據的字典
            
        Returns:
            int: 記錄的步數 ID
        """
        step_id = turn_data.get("id", self.stats["total_steps"])
        
        record = InteractionRecord(
            step_id=step_id,
            user_input=turn_data.get("user_input", ""),
            response=turn_data.get("response", ""),
            hexagram=turn_data.get("hexagram", 0),
            phase=turn_data.get("phase", "seed"),
            energy=turn_data.get("energy", 0.5),
            efficacy_snapshot=turn_data.get("efficacy_snapshot", {}),
            timestamp=turn_data.get("timestamp", time.time()),
            metadata=turn_data.get("metadata", {})
        )
        
        # 寫入文件
        try:
            with open(self.interactions_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record.to_dict(), ensure_ascii=False) + '\n')
        except IOError as e:
            print(f"Warning: Failed to write interaction: {e}")
            
        # 更新緩存
        self._interactions_cache.append(record)
        
        # 更新統計
        phase = record.phase
        if phase in self.stats["phase_counts"]:
            self.stats["phase_counts"][phase] += 1
        self.stats["total_steps"] = step_id + 1
        
        # 更新平均回應長度
        total_len = self.stats["avg_response_length"] * (self.stats["total_steps"] - 1)
        total_len += len(record.response)
        self.stats["avg_response_length"] = total_len / self.stats["total_steps"]
        
        # 週期性寫入自傳記憶
        if step_id % 10 == 0:
            self._write_autobiography(record)
            
        return step_id
    
    def _write_autobiography(self, record: InteractionRecord) -> None:
        """寫入自傳式記憶"""
        autobio = AutobiographyEntry(
            step=record.step_id,
            hex=record.hexagram,
            phase=record.phase,
            efficacy=list(record.efficacy_snapshot.values())[0] if record.efficacy_snapshot else None,
            summary=self._generate_summary(record),
            timestamp=record.timestamp
        )
        
        try:
            with open(self.autobio_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(autobio.to_dict(), ensure_ascii=False) + '\n')
            self._autobio_cache.append(autobio)
        except IOError as e:
            print(f"Warning: Failed to write autobiography: {e}")
    
    def _generate_summary(self, record: InteractionRecord) -> str:
        """生成交互摘要"""
        input_len = len(record.user_input)
        response_len = len(record.response)
        
        if input_len > 100:
            input_preview = record.user_input[:50] + "..."
        else:
            input_preview = record.user_input
            
        return f"用戶輸入 {input_len} 字，回覆 {response_len} 字，能量 {record.energy:.2f}"
    
    def record_feedback(
        self,
        step_id: int,
        score: float,
        comment: Optional[str] = None,
        feedback_type: str = "explicit"
    ) -> None:
        """
        記錄用戶反饋
        
        Args:
            step_id: 關聯的步數 ID
            score: 評分 (0.0-1.0)
            comment: 可選的評論
            feedback_type: 反饋類型
        """
        feedback = FeedbackRecord(
            step_id=step_id,
            score=score,
            comment=comment,
            feedback_type=feedback_type,
            timestamp=time.time()
        )
        
        try:
            with open(self.feedback_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(feedback.to_dict(), ensure_ascii=False) + '\n')
            self.stats["feedback_count"] += 1
        except IOError as e:
            print(f"Warning: Failed to write feedback: {e}")
    
    def get_interaction_by_step(self, step_id: int) -> Optional[InteractionRecord]:
        """
        根據步數 ID 獲取交互記錄
        
        Args:
            step_id: 步數 ID
            
        Returns:
            Optional[InteractionRecord]: 找到的記錄，否則 None
        """
        # 先檢查緩存
        for record in reversed(self._interactions_cache):
            if record.step_id == step_id:
                return record
                
        # 從文件搜索
        if self.interactions_file.exists():
            try:
                with open(self.interactions_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            data = json.loads(line.strip())
                            if data.get("step_id") == step_id:
                                return InteractionRecord.from_dict(data)
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
                
        return None
    
    def get_recent_context(self, limit: int = 5) -> List[InteractionRecord]:
        """
        獲取最近的交互上下文
        
        Args:
            limit: 返回數量限制
            
        Returns:
            List[InteractionRecord]: 最近交互記錄列表
        """
        records = list(self._interactions_cache)[-limit:]
        return records
    
    def get_phase_efficacy(self) -> Dict[str, float]:
        """獲取相位效能統計"""
        return self.stats["phase_efficacy"].copy()
    
    def get_feedback_by_step(self, step_id: int) -> List[FeedbackRecord]:
        """
        獲取某步數的所有反饋
        
        Args:
            step_id: 步數 ID
            
        Returns:
            List[FeedbackRecord]: 反饋記錄列表
        """
        feedbacks = []
        
        if self.feedback_file.exists():
            try:
                with open(self.feedback_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            data = json.loads(line.strip())
                            if data.get("step_id") == step_id:
                                feedbacks.append(FeedbackRecord.from_dict(data))
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
                
        return feedbacks
    
    def get_avg_feedback_score(self, window: Optional[int] = None) -> float:
        """
        獲取平均反饋評分
        
        Args:
            window: 可選的窗口大小
            
        Returns:
            float: 平均評分
        """
        scores = []
        
        if self.feedback_file.exists():
            try:
                with open(self.feedback_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if window:
                        lines = lines[-window:]
                    for line in lines:
                        try:
                            data = json.loads(line.strip())
                            scores.append(data.get("score", 0.5))
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
                
        return sum(scores) / len(scores) if scores else 0.5
    
    def get_autobiography_summary(self, limit: int = 10) -> List[AutobiographyEntry]:
        """
        獲取自傳式記憶摘要
        
        Args:
            limit: 返回數量
            
        Returns:
            List[AutobiographyEntry]: 自傳記憶條目列表
        """
        return list(self._autobio_cache)[-limit:]
    
    def search_interactions(self, keyword: str, limit: int = 10) -> List[InteractionRecord]:
        """
        搜索包含關鍵字的交互
        
        Args:
            keyword: 搜索關鍵字
            limit: 返回數量
            
        Returns:
            List[InteractionRecord]: 匹配的記錄
        """
        results = []
        
        if self.interactions_file.exists():
            try:
                with open(self.interactions_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            data = json.loads(line.strip())
                            if keyword.lower() in data.get("user_input", "").lower() or \
                               keyword.lower() in data.get("response", "").lower():
                                results.append(InteractionRecord.from_dict(data))
                                if len(results) >= limit:
                                    break
                        except json.JSONDecodeError:
                            continue
            except IOError:
                pass
                
        return results
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """
        獲取記憶統計信息
        
        Returns:
            Dict: 包含各種統計信息的字典
        """
        return {
            "total_interactions": self.stats["total_steps"],
            "total_feedback": self.stats["feedback_count"],
            "phase_distribution": self.stats["phase_counts"],
            "avg_response_length": self.stats["avg_response_length"],
            "avg_feedback_score": self.get_avg_feedback_score(),
            "memory_files": {
                "interactions": str(self.interactions_file),
                "autobiography": str(self.autobio_file),
                "feedback": str(self.feedback_file),
                "stats": str(self.stats_file)
            }
        }
    
    def save_learning_state(self, state: Dict) -> None:
        """
        保存學習狀態
        
        Args:
            state: 學習狀態字典
        """
        state["saved_at"] = time.time()
        try:
            with open(self.learning_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Warning: Failed to save learning state: {e}")
    
    def load_learning_state(self) -> Optional[Dict]:
        """
        載入學習狀態
        
        Returns:
            Optional[Dict]: 學習狀態字典
        """
        if self.learning_file.exists():
            try:
                with open(self.learning_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return None
    
    def clear_old_data(self, before_step: int) -> int:
        """
        清除指定步數之前的舊數據
        
        Args:
            before_step: 刪除此步數之前的所有數據
            
        Returns:
            int: 刪除的記錄數
        """
        deleted = 0
        
        # 清除交互文件
        if self.interactions_file.exists():
            try:
                with open(self.interactions_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                remaining = [line for line in lines if 
                            json.loads(line).get("step_id", 0) >= before_step]
                
                if len(remaining) < len(lines):
                    with open(self.interactions_file, 'w', encoding='utf-8') as f:
                        f.writelines(remaining)
                    deleted = len(lines) - len(remaining)
                    
            except (json.JSONDecodeError, IOError):
                pass
                
        # 清除反饋文件
        if self.feedback_file.exists():
            try:
                with open(self.feedback_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                remaining = [line for line in lines if 
                            json.loads(line).get("step_id", 0) >= before_step]
                
                if len(remaining) < len(lines):
                    with open(self.feedback_file, 'w', encoding='utf-8') as f:
                        f.writelines(remaining)
                    deleted += len(lines) - len(remaining)
                    
            except (json.JSONDecodeError, IOError):
                pass
                
        # 清除自傳文件
        if self.autobio_file.exists():
            try:
                with open(self.autobio_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                remaining = [line for line in lines if 
                            json.loads(line).get("step", 0) >= before_step]
                
                if len(remaining) < len(lines):
                    with open(self.autobio_file, 'w', encoding='utf-8') as f:
                        f.writelines(remaining)
                        
            except (json.JSONDecodeError, IOError):
                pass
                
        # 更新緩存
        self._interactions_cache = deque(
            [r for r in self._interactions_cache if r.step_id >= before_step],
            maxlen=100
        )
        self._autobio_cache = deque(
            [r for r in self._autobio_cache if r.step >= before_step],
            maxlen=50
        )
        
        return deleted
    
    def __repr__(self) -> str:
        return (f"Q1MemoryLayer(session={self.session_id}, "
                f"total_steps={self.stats['total_steps']}, "
                f"feedback={self.stats['feedback_count']})")
