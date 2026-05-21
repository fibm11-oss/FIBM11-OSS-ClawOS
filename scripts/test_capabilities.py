#!/usr/bin/env python3
"""
ClawOS Capability Bootstrap Test
================================

Verifies that ClawOS can discover tools and skills, probe safe capabilities,
and expose explicit self-knowledge to the agent context.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.autonomous_loop import AutonomousClaw


def test_capability_bootstrap():
    print("=" * 50)
    print("ClawOS Capability Bootstrap Test")
    print("=" * 50)

    claw = AutonomousClaw()
    status = claw.get_status()

    capabilities = status["capabilities"]
    assert capabilities["total"] >= 14, "Expected tools plus skill-system records"
    assert capabilities["by_status"].get("verified", 0) >= 5, "Expected verified safe capabilities"

    skill_names = [skill["name"] for skill in status["skills"]["skills"]]
    assert "tool-use-bootstrap" in skill_names, "Tool-use bootstrap skill not discovered"

    context = claw.get_agent_context()
    capability_text = context["capabilities"]
    assert "You are not only a language model" in capability_text
    assert "web_search" in capability_text
    assert "shell_exec" in capability_text
    assert "tool-use-bootstrap" in context["skills"]

    cap_file = Path("./memory/capabilities.json")
    assert cap_file.exists(), "Capability report was not persisted"

    print(f"[OK] Capability records: {capabilities['total']}")
    print(f"[OK] Verified: {capabilities['by_status'].get('verified', 0)}")
    print(f"[OK] Skills: {', '.join(skill_names)}")
    print("=" * 50)
    print("Capability bootstrap test passed!")
    print("=" * 50)


if __name__ == "__main__":
    test_capability_bootstrap()
