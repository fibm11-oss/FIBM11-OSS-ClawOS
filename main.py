#!/usr/bin/env python3
"""
ClawOS Main Entry Point
========================

Starts the autonomous agent system.

Usage:
    python main.py              # Start autonomous mode
    python main.py --task "..." # Queue a task and start
    python main.py --status     # Show current status
    python main.py --test       # Run smoke test

Author: Claw (Self-Designed)
Version: 2.0.0
"""

import sys
import time
import signal
import logging
from pathlib import Path

# Add core to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging before importing Claw
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
    ]
)
logger = logging.getLogger("claw.main")


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info("[ClawOS] Shutdown signal received, stopping...")
    from core.autonomous_loop import get_claw
    claw = get_claw()
    claw.stop()
    sys.exit(0)


def run_smoke_test(claw):
    """Quick smoke test for all ClawOS layers"""
    import json

    print("=" * 50)
    print("ClawOS v2.0 Smoke Test")
    print("=" * 50)

    # 1. Identity
    print(f"\n[1] Identity: {claw.identity}")

    # 2. Personality
    print(f"[2] Personality: {claw.personality}")

    # 3. Values
    print(f"[3] Values: {claw.values}")
    top_vals = [v.name for v in claw.values.get_top_values(3)]
    print(f"    Top values: {top_vals}")

    # 4. Memory
    print(f"[4] Memory: {claw.memory}")
    claw.memory.remember({
        "content": "Smoke test: system started OK",
        "type": "system_event",
        "importance": 0.5,
        "tags": ["test"],
    })
    recalled = claw.memory.recall("smoke test")
    print(f"    Recall test: {'PASS' if recalled else 'FAIL'}")

    # 5. Planner
    plan = claw.planner.create_plan(
        "Create a test file", {"path": "./memory/test_v2.txt"}
    )
    print(f"[5] Planner: {len(plan.tasks)} tasks, {len(plan.waves)} waves")

    # 6. Executor
    wave = claw.planner.get_current_wave()
    if wave:
        results = claw.executor.execute_wave(wave)
        print(f"[6] Executor: {len(results)} results")
        for r in results:
            status = "OK" if r.success else f"FAIL ({r.error})"
            print(f"    {r.task_id}: {status} ({r.execution_time:.3f}s)")

    # 7. Resource
    print(f"[7] Resource: {claw.resource_monitor.status()}")

    # 8. Full status
    print("\n--- Full Status ---")
    status = claw.get_status()
    # Only print summary, not full details
    print(f"    Identity OK: {status['identity'][:50]}...")
    print(f"    Tools available: {len(status['tools'])}")
    print(f"    Queued tasks: {status['queued_tasks']}")

    print("\n" + "=" * 50)
    print("Smoke test COMPLETE!")
    print("=" * 50)


def main():
    """Main entry point"""
    from core.autonomous_loop import get_claw

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    claw = get_claw()

    # Parse arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--task" and len(sys.argv) > 2:
            goal = sys.argv[2]
            claw.queue_task(goal)
            logger.info(f"[ClawOS] Queued task: {goal}")
        elif sys.argv[1] == "--status":
            import json
            status = claw.get_status()
            print(json.dumps(status, ensure_ascii=False, indent=2, default=str))
            return
        elif sys.argv[1] == "--test":
            run_smoke_test(claw)
            return

    # Start autonomous loop
    logger.info("=" * 50)
    logger.info(f"ClawOS v{claw.identity.VERSION} - Starting")
    logger.info("=" * 50)

    claw.start()

    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        signal_handler(signal.SIGINT, None)


if __name__ == "__main__":
    main()
