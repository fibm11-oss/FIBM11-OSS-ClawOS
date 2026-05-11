"""
學習與參數固化模組 (Learning and Parameter Consolidation Module)
================================================================

負責持久化存儲和加載 Agent 的學習狀態，包括策略配置和監控快照。

This module is responsible for persistent storage and loading of the Agent's
learning state, including strategy configuration and monitoring snapshots.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

import json
from pathlib import Path
from typing import Dict, Optional, Any
from datetime import datetime
import time


class Q1Learning:
    """
    Q1 學習狀態管理器
    
    負責持久化存儲：
    - 自適應策略配置
    - 元認知監控快照
    - 學習進度追蹤
    
    Attributes:
        storage_path: 存儲路徑
        strategy: 策略對象引用
        monitor: 監控器對象引用
    """
    
    def __init__(
        self,
        storage_path: Path,
        strategy: Any,
        monitor: Any,
        save_interval: int = 100
    ):
        """
        初始化學習管理器
        
        Args:
            storage_path: 存儲目錄路徑
            strategy: 自適應策略對象
            monitor: 元認知監控器對象
            save_interval: 保存間隔（步數）
        """
        self.storage_path = Path(storage_path)
        self.strategy_file = self.storage_path / "strategy.json"
        self.monitor_file = self.storage_path / "monitor_snapshot.json"
        self.progress_file = self.storage_path / "learning_progress.json"
        
        self.strategy = strategy
        self.monitor = monitor
        self.save_interval = save_interval
        
        # 確保目錄存在
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # 初始化進度追蹤
        self.progress = {
            "total_saves": 0,
            "last_save_step": 0,
            "last_save_time": None,
            "created_at": time.time()
        }
        
    def save(self) -> bool:
        """
        保存當前學習狀態
        
        Returns:
            bool: 是否保存成功
        """
        try:
            # 保存策略
            with open(self.strategy_file, 'w', encoding='utf-8') as f:
                json.dump(self.strategy.to_dict(), f, ensure_ascii=False, indent=2)
                
            # 保存監控快照
            with open(self.monitor_file, 'w', encoding='utf-8') as f:
                json.dump(self.monitor.export_stats(), f, ensure_ascii=False, indent=2)
                
            # 更新進度
            self.progress["total_saves"] += 1
            self.progress["last_save_time"] = time.time()
            self._save_progress()
            
            return True
            
        except (IOError, TypeError) as e:
            print(f"Warning: Failed to save learning state: {e}")
            return False
            
    def _save_progress(self) -> None:
        """保存進度信息"""
        try:
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(self.progress, f, ensure_ascii=False, indent=2)
        except IOError:
            pass
            
    def load(self) -> bool:
        """
        加載學習狀態
        
        Returns:
            bool: 是否加載成功
        """
        strategy_loaded = False
        monitor_loaded = False
        
        # 加載策略
        if self.strategy_file.exists():
            try:
                with open(self.strategy_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.strategy.from_dict(data)
                strategy_loaded = True
            except (json.JSONDecodeError, IOError, AttributeError) as e:
                print(f"Warning: Failed to load strategy: {e}")
                
        # 加載監控快照
        if self.monitor_file.exists():
            try:
                with open(self.monitor_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
                    self.monitor.load_stats(stats)
                monitor_loaded = True
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load monitor stats: {e}")
                
        # 加載進度
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    saved_progress = json.load(f)
                    self.progress.update(saved_progress)
            except (json.JSONDecodeError, IOError):
                pass
                
        return strategy_loaded or monitor_loaded
    
    def maybe_save(self, step_count: int) -> bool:
        """
        條件保存：僅在達到保存間隔時保存
        
        Args:
            step_count: 當前步數
            
        Returns:
            bool: 是否執行了保存
        """
        if step_count - self.progress["last_save_step"] >= self.save_interval:
            self.progress["last_save_step"] = step_count
            return self.save()
        return False
    
    def export_full_state(self) -> Dict:
        """
        導出完整學習狀態
        
        Returns:
            Dict: 包含所有學習數據的字典
        """
        return {
            "strategy": self.strategy.to_dict(),
            "monitor_stats": self.monitor.export_stats(),
            "progress": self.progress.copy(),
            "export_time": time.time()
        }
    
    def import_full_state(self, state: Dict) -> bool:
        """
        導入完整學習狀態
        
        Args:
            state: 狀態字典
            
        Returns:
            bool: 是否導入成功
        """
        try:
            if "strategy" in state:
                self.strategy.from_dict(state["strategy"])
            if "monitor_stats" in state:
                self.monitor.load_stats(state["monitor_stats"])
            if "progress" in state:
                self.progress.update(state["progress"])
            return True
        except (KeyError, TypeError) as e:
            print(f"Warning: Failed to import state: {e}")
            return False
    
    def get_progress_summary(self) -> Dict:
        """獲取進度摘要"""
        return {
            "total_saves": self.progress["total_saves"],
            "last_save_step": self.progress["last_save_step"],
            "save_interval": self.save_interval,
            "last_save_time": self.progress.get("last_save_time"),
            "created_at": self.progress["created_at"]
        }
    
    def reset(self) -> None:
        """重置學習狀態"""
        if self.strategy_file.exists():
            self.strategy_file.unlink()
        if self.monitor_file.exists():
            self.monitor_file.unlink()
        if self.progress_file.exists():
            self.progress_file.unlink()
            
        self.progress = {
            "total_saves": 0,
            "last_save_step": 0,
            "last_save_time": None,
            "created_at": time.time()
        }
