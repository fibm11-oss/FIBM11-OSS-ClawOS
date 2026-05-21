"""
ClawOS Capability Bootstrap
===========================

Builds a verified capability model at startup.

This addresses a common agent failure mode: the model may be told it has
tools, terminal access, web access, or skills, yet still behave as if it is
only a language model. ClawOS fixes that by exposing declared capabilities,
probing safe tools, and persisting the resulting self-knowledge.
"""

import json
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class CapabilityRecord:
    """One declared or verified capability."""

    name: str
    kind: str
    status: str
    description: str
    risk: str = "safe"
    zone: str = "autonomous"
    evidence: str = ""
    last_checked: Optional[float] = None


@dataclass
class CapabilityReport:
    """Snapshot of current capability self-knowledge."""

    generated_at: float
    records: List[CapabilityRecord] = field(default_factory=list)
    guidance: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "records": [asdict(record) for record in self.records],
            "guidance": self.guidance,
        }


class CapabilityBootstrap:
    """
    Maintains capability self-knowledge for tools, terminal, web, and skills.
    """

    SAFE_PROBES = {
        "get_time": {},
        "calculator": {"expression": "2 + 3 * 4"},
        "system_info": {},
        "list_dir": {"path": "."},
    }

    def __init__(
        self,
        tools: Any,
        skills: Any = None,
        storage_path: str = "./memory/capabilities.json",
    ):
        self.tools = tools
        self.skills = skills
        self.storage_path = Path(storage_path)
        self.report = self._load_or_empty()

    def _load_or_empty(self) -> CapabilityReport:
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding="utf-8"))
                records = [CapabilityRecord(**item) for item in data.get("records", [])]
                return CapabilityReport(
                    generated_at=data.get("generated_at", time.time()),
                    records=records,
                    guidance=data.get("guidance", []),
                )
            except (json.JSONDecodeError, TypeError, OSError):
                pass
        return CapabilityReport(generated_at=time.time())

    def refresh(self, run_probes: bool = True) -> CapabilityReport:
        records: List[CapabilityRecord] = []
        tool_specs = self.tools.list_available() if self.tools else []

        for spec in tool_specs:
            record = CapabilityRecord(
                name=spec["name"],
                kind="tool",
                status="declared" if spec.get("has_handler") else "missing_handler",
                description=spec.get("description", ""),
                risk=spec.get("risk", "safe"),
                zone=spec.get("zone", "autonomous"),
                evidence="registered handler" if spec.get("has_handler") else "no handler",
            )
            records.append(record)

        if run_probes:
            self._probe_safe_tools(records)

        self._mark_special_capabilities(records)
        self._add_skill_records(records)

        report = CapabilityReport(
            generated_at=time.time(),
            records=records,
            guidance=self._build_guidance(records),
        )
        self.report = report
        self._save(report)
        return report

    def _probe_safe_tools(self, records: List[CapabilityRecord]) -> None:
        by_name = {record.name: record for record in records}
        for name, params in self.SAFE_PROBES.items():
            record = by_name.get(name)
            if not record or record.status == "missing_handler":
                continue
            result = self.tools.execute(name, params)
            record.last_checked = time.time()
            if result.success:
                record.status = "verified"
                record.evidence = f"safe probe succeeded in {result.execution_time:.3f}s"
            else:
                record.status = "failed_probe"
                record.evidence = result.error or "probe failed"

    def _mark_special_capabilities(self, records: List[CapabilityRecord]) -> None:
        by_name = {record.name: record for record in records}

        shell = by_name.get("shell_exec")
        if shell:
            shell.status = "available_with_authorization"
            shell.evidence = "Zone C terminal capability; requires explicit authorization."

        for name in ("web_search", "web_fetch"):
            web = by_name.get(name)
            if web and web.status == "declared":
                web.status = "available_unprobed"
                web.evidence = "Network capability registered; not probed during safe startup."

    def _add_skill_records(self, records: List[CapabilityRecord]) -> None:
        if not self.skills:
            records.append(CapabilityRecord(
                name="skill_registry",
                kind="skill_system",
                status="not_configured",
                description="No SkillRegistry attached.",
                evidence="skills dependency missing",
            ))
            return

        skills = self.skills.list_available()
        records.append(CapabilityRecord(
            name="skill_registry",
            kind="skill_system",
            status="verified",
            description="Discovers local SKILL.md procedures.",
            evidence=f"{len(skills)} skill(s) discovered",
        ))
        for skill in skills:
            records.append(CapabilityRecord(
                name=skill["name"],
                kind="skill",
                status="available",
                description=skill["summary"],
                evidence=skill["path"],
            ))

    @staticmethod
    def _build_guidance(records: List[CapabilityRecord]) -> List[str]:
        names = {record.name: record for record in records}
        guidance = [
            "You are not only a language model inside ClawOS; you have an explicit capability registry.",
            "Before saying a capability is impossible, inspect this report and the tool registry.",
            "Never claim a tool was used unless an execution result exists.",
        ]
        if "web_search" in names:
            guidance.append("Use web_search/web_fetch for current or external facts; do not rely on memory alone.")
        if "shell_exec" in names:
            guidance.append("Terminal execution exists as shell_exec but is restricted and requires authorization.")
        if any(record.kind == "skill" for record in records):
            guidance.append("Use discovered skills as durable procedures before improvising.")
        return guidance

    def _save(self, report: CapabilityReport) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage_path.write_text(
            json.dumps(report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def to_prompt_context(self) -> str:
        report = self.report
        lines = ["=== Capability Bootstrap ==="]
        for guidance in report.guidance:
            lines.append(f"- {guidance}")
        lines.append("Capabilities:")
        for record in report.records:
            lines.append(
                f"- {record.name} [{record.kind}/{record.status}] "
                f"zone={record.zone} risk={record.risk}: {record.description}"
            )
        return "\n".join(lines)

    def status(self) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for record in self.report.records:
            counts[record.status] = counts.get(record.status, 0) + 1
        return {
            "storage_path": str(self.storage_path),
            "generated_at": self.report.generated_at,
            "total": len(self.report.records),
            "by_status": counts,
            "guidance": self.report.guidance,
        }
