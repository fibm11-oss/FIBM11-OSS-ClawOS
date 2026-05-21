"""
ClawOS Skill Registry
=====================

Discovers local SKILL.md files and exposes them as explicit capabilities.

A skill is not magic prompt text. It is a named procedure the agent can inspect
before work. Keeping skills discoverable prevents the agent from forgetting
that skills exist when the system prompt is vague or compressed.
"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class SkillSpec:
    """Discovered skill metadata."""

    name: str
    path: str
    summary: str
    source: str

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)


class SkillRegistry:
    """File-backed skill discovery."""

    def __init__(self, roots: Optional[List[str]] = None):
        self.roots = [Path(root) for root in (roots or ["./skills", "./memory/skills"])]
        self._skills: Dict[str, SkillSpec] = {}
        self.refresh()

    def refresh(self) -> Dict[str, SkillSpec]:
        """Rescan skill roots for SKILL.md files."""
        self._skills = {}
        for root in self.roots:
            if not root.exists():
                continue
            for skill_file in root.glob("*/SKILL.md"):
                spec = self._load_skill(skill_file, root)
                self._skills[spec.name] = spec
        return self._skills

    def _load_skill(self, skill_file: Path, root: Path) -> SkillSpec:
        name = skill_file.parent.name
        summary = ""
        try:
            for line in skill_file.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                summary = stripped[:240]
                break
        except OSError:
            summary = ""
        return SkillSpec(
            name=name,
            path=str(skill_file),
            summary=summary or "No summary provided.",
            source=str(root),
        )

    def get(self, name: str) -> Optional[SkillSpec]:
        return self._skills.get(name)

    def list_available(self) -> List[Dict[str, str]]:
        return [skill.to_dict() for skill in sorted(self._skills.values(), key=lambda s: s.name)]

    def to_prompt_context(self) -> str:
        if not self._skills:
            return "No local skills discovered. Create ./memory/skills/<name>/SKILL.md to teach a durable procedure."

        lines = ["Local skills discovered:"]
        for skill in self.list_available():
            lines.append(f"- {skill['name']}: {skill['summary']} ({skill['path']})")
        return "\n".join(lines)

    def status(self) -> Dict[str, object]:
        return {
            "roots": [str(root) for root in self.roots],
            "total": len(self._skills),
            "skills": self.list_available(),
        }
