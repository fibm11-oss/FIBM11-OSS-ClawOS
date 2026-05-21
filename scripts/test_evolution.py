#!/usr/bin/env python3
"""
ClawOS Self-Evolution Test
==========================

Verifies that task reflection is persisted into the evolution ledger and
exposed through system status.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.autonomous_loop import AutonomousClaw


def test_self_evolution_loop():
    print("=" * 50)
    print("ClawOS Self-Evolution Test")
    print("=" * 50)

    claw = AutonomousClaw()
    before = claw.evolution.status()["events_recorded"]
    claw.queue_task("Create a self evolution test file")
    task = claw._task_queue.pop(0)
    claw._execute_task(task)

    evolution_dir = Path("./memory/evolution")
    status = claw.get_status()["evolution"]
    assert status["ledger_exists"], "Evolution ledger was not created"
    assert status["events_recorded"] >= before + 1, "No evolution events were recorded"
    assert status["mode"] == "observe_reflect_record"

    ledger_path = evolution_dir / "events.jsonl"
    policy_path = evolution_dir / "policy.json"
    assert ledger_path.exists(), "events.jsonl missing"
    assert policy_path.exists(), "policy.json missing"

    ledger = ledger_path.read_text(encoding="utf-8")
    assert "Create a self evolution test file" in ledger

    print(f"[OK] Evolution events: {status['events_recorded']}")
    print(f"[OK] Open followups: {status['open_followups']}")
    print("=" * 50)
    print("Self-evolution test passed!")
    print("=" * 50)


if __name__ == "__main__":
    test_self_evolution_loop()
