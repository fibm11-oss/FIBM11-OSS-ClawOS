"""
ClawOS Legacy Modules Archive
==============================

These files are archived from the Q1/ClawOS v1 codebase.
They are NOT imported or used by the current v2 autonomous loop.

Archived files:
    - planner_v1.py       (529 lines)  Old PlannerFSM with FSM states
    - metacognition_v1.py (567 lines)  Old MetaCognitiveMonitor with 4-phase model
    - memory_v1.py        (721 lines)  Old Q1MemoryLayer monolithic memory
    - rhythm_v1.py        (422 lines)  Old Q6 rhythm engine (六爻 hexagram)
    - observability_v1.py (231 lines)  Old Q1Metrics Prometheus integration

Total archived: ~2,470 lines

Why archived instead of deleted:
    - Reference for original design decisions
    - Contain unique algorithms (4-phase rhythm, original FSM)
    - May be useful for future reference or re-implementation

How to reference if needed:
    from core.legacy.planner_v1 import PlannerFSM
    from core.legacy.rhythm_v1 import Q6RhythmEngine
"""
