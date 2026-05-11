"""
ClawOS Core Memory (L3)
========================

核心记忆 —— 最精炼、最重要的信息。

存储格式：单一 Markdown 文件 (MEMORY.md)
生命周期：永久
特点：每次启动必须读取，极高频访问

Author: Claw
Version: 2.0.0
"""

import time
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("claw.memory.l3")


class CoreMemory:
    """
    核心记忆 (L3)。

    最精炼的信息——每次启动都必须读取。
    由 L2 高频条目自动提炼，或用户明确要求写入。
    """

    def __init__(self, storage_path: str = "./memory/core/MEMORY.md"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

    def read(self) -> str:
        """读取核心记忆"""
        if self.storage_path.exists():
            try:
                return self.storage_path.read_text(encoding='utf-8')
            except IOError as e:
                logger.error(f"[L3] 读取失败: {e}")
        return ""

    def update(self, content: str) -> None:
        """
        更新核心记忆。

        注意：这是覆盖式更新，调用者应确保内容完整。
        """
        try:
            self.storage_path.write_text(content, encoding='utf-8')
            logger.info(f"[L3] 核心记忆已更新 ({len(content)} chars)")
        except IOError as e:
            logger.error(f"[L3] 写入失败: {e}")

    def append_section(self, section_name: str, content: str) -> None:
        """追加一个章节到核心记忆"""
        current = self.read()
        new_section = f"\n## {section_name}\n\n{content}\n"
        self.update(current + new_section)

    def update_section(self, section_name: str, new_content: str) -> bool:
        """更新指定章节的内容"""
        current = self.read()
        lines = current.split("\n")

        # 找到章节开始和结束位置
        start_idx = None
        end_idx = len(lines)

        for i, line in enumerate(lines):
            if line.strip() == f"## {section_name}" or \
               line.strip() == f"# {section_name}":
                start_idx = i
                continue
            if start_idx is not None and line.startswith("## "):
                end_idx = i
                break

        if start_idx is None:
            # 章节不存在，追加
            self.append_section(section_name, new_content)
            return True

        # 替换章节内容
        new_lines = lines[:start_idx]
        new_lines.append(f"## {section_name}")
        new_lines.append("")
        new_lines.append(new_content)
        new_lines.extend(lines[end_idx:])

        self.update("\n".join(new_lines))
        return True

    def exists(self) -> bool:
        """核心记忆文件是否存在"""
        return self.storage_path.exists()

    def status(self) -> dict:
        """状态信息"""
        content = self.read()
        lines = content.split("\n") if content else []
        sections = [l for l in lines if l.startswith("## ")]
        return {
            "exists": self.exists(),
            "path": str(self.storage_path),
            "size_chars": len(content),
            "sections": [s.strip("# ").strip() for s in sections],
            "line_count": len(lines),
        }
