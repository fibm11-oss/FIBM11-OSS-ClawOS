"""
ClawOS Semantic Memory (L2)
=============================

长期记忆 —— 知识、经验、用户偏好。

存储格式：Markdown 文件
生命周期：永久（从未被检索的条目 30 天后清理）

Author: Claw
Version: 2.0.0
"""

import json
import time
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger("claw.memory.l2")


class SemanticMemory:
    """
    长期记忆 (L2)。

    以 Markdown 文件形式存储知识，支持关键词搜索和标签过滤。
    """

    def __init__(self, storage_path: str = "./memory/knowledge"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # 访问记录（用于遗忘协议）
        self._access_log_path = self.storage_path.parent / "l2_access_log.json"
        self._access_log = self._load_access_log()

    def _load_access_log(self) -> Dict[str, int]:
        """加载访问记录"""
        if self._access_log_path.exists():
            try:
                with open(self._access_log_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_access_log(self):
        """保存访问记录"""
        try:
            with open(self._access_log_path, 'w', encoding='utf-8') as f:
                json.dump(self._access_log, f, ensure_ascii=False, indent=2)
        except IOError as e:
            logger.error(f"[L2] 保存访问记录失败: {e}")

    def store(
        self,
        title: str,
        content: str,
        tags: Optional[List[str]] = None,
        filename: Optional[str] = None,
    ) -> str:
        """
        存储一条知识记录。

        Returns:
            文件路径
        """
        if not filename:
            # 生成安全的文件名
            safe_name = "".join(
                c for c in title if c.isalnum() or c in ("_", "-", " ")
            ).strip()[:50]
            safe_name = safe_name.replace(" ", "_").lower()
            filename = f"{safe_name}.md"

        file_path = self.storage_path / filename

        # 生成 Markdown 内容
        md_content = f"# {title}\n\n"
        if tags:
            md_content += f"**Tags**: {', '.join(tags)}\n\n"
        md_content += f"_Created: {datetime.now().isoformat()}_\n\n---\n\n"
        md_content += content

        try:
            file_path.write_text(md_content, encoding='utf-8')
            logger.info(f"[L2] 存储知识: {filename}")
            return str(file_path)
        except IOError as e:
            logger.error(f"[L2] 存储失败: {e}")
            return ""

    def read(self, filename: str) -> Optional[str]:
        """读取指定知识文件"""
        file_path = self.storage_path / filename
        if not file_path.exists():
            return None
        # 记录访问
        self._access_log[filename] = self._access_log.get(filename, 0) + 1
        self._save_access_log()
        try:
            return file_path.read_text(encoding='utf-8')
        except IOError:
            return None

    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        搜索知识文件。

        Returns:
            [{"path": ..., "filename": ..., "content": ..., "tags": ...}]
        """
        query_lower = query.lower()
        results = []

        for file_path in self.storage_path.glob("*.md"):
            try:
                content = file_path.read_text(encoding='utf-8').lower()
                if query_lower in content:
                    # 提取标签
                    tags = []
                    for line in content.split("\n"):
                        if "tags" in line.lower() and ":" in line:
                            tags_str = line.split(":", 1)[1].strip()
                            tags = [t.strip() for t in tags_str.split(",")]
                            break

                    # 记录访问
                    self._access_log[file_path.name] = \
                        self._access_log.get(file_path.name, 0) + 1

                    results.append({
                        "path": str(file_path),
                        "filename": file_path.name,
                        "content": file_path.read_text(encoding='utf-8')[:500],
                        "tags": tags,
                    })
                    if len(results) >= limit:
                        break
            except IOError:
                continue

        self._save_access_log()
        return results

    def list_all(self) -> List[Dict[str, Any]]:
        """列出所有知识文件"""
        files = []
        for file_path in self.storage_path.glob("*.md"):
            try:
                content = file_path.read_text(encoding='utf-8')
                # 提取标题（第一行）
                title = ""
                for line in content.split("\n"):
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
                files.append({
                    "path": str(file_path),
                    "filename": file_path.name,
                    "title": title,
                    "size": len(content),
                    "access_count": self._access_log.get(file_path.name, 0),
                })
            except IOError:
                continue
        return files

    def delete(self, filename: str) -> bool:
        """删除知识文件"""
        file_path = self.storage_path / filename
        if file_path.exists():
            file_path.unlink()
            self._access_log.pop(filename, None)
            self._save_access_log()
            return True
        return False

    def get_access_count(self, filename: str) -> int:
        """获取文件被访问的次数"""
        return self._access_log.get(filename, 0)

    def status(self) -> Dict[str, Any]:
        """状态信息"""
        files = self.list_all()
        return {
            "total_files": len(files),
            "storage_path": str(self.storage_path),
            "files": files,
        }
