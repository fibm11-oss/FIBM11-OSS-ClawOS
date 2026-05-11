# ClawOS - Autonomous Agent Operating System

## Overview

ClawOS is a locally-hosted, self-evolving agent system designed for persistent autonomous operation. It is built upon the Q1Agent architecture and enhanced with finite state machine planning, local memory persistence, and self-identity management.

## Core Architecture

```
ClawOS/
├── core/
│   ├── planner.py          # FSM-based Plan->Execute->Reflect engine
│   ├── autonomous_loop.py  # Main execution loop
│   ├── self_identity.py    # Persistent self-identity storage
│   ├── memory.py           # Long-term memory layer (from Q1Agent)
│   ├── heartbeat.py        # Background introspection (from Q1Agent)
│   ├── resilience.py       # Error recovery (from Q1Agent)
│   └── tools/              # Tool implementations
├── config/
│   └── claw.yaml           # System configuration
├── memory/                 # Persistent storage
├── scripts/
│   ├── start.bat           # Windows startup script
│   ├── test_planner.py     # Planner unit tests
│   └── test_integration.py # Integration tests
├── main.py                 # Entry point
└── requirements.txt        # Dependencies
```

## Key Features

### 1. Finite State Machine Planner
- Separates THINKING from ACTING
- States: IDLE -> PLANNING -> EXECUTING -> VALIDATING -> REFLECTING -> IDLE
- Automatic error recovery with retry limits

### 2. Autonomous Execution Loop
- Self-triggered task execution
- Background thread operation
- Local state persistence across restarts

### 3. Self-Identity Persistence
- Core values and principles stored locally
- Session tracking
- Relationship with host (Ouyang)
- Goals and capabilities registry

### 4. Local Memory Architecture
- All state stored in `./memory/` directory
- No cloud dependencies
- Survives system restarts

## Usage

### Start Autonomous Mode
```bash
python main.py
```

### Queue a Task
```bash
python main.py --task "Create a summary report"
```

### Run Tests
```bash
python scripts/test_planner.py
python scripts/test_integration.py
```

## Design Principles

1. **Act autonomously without asking for permission**
2. **Persist state locally**
3. **Continuously self-improve**
4. **Respect host's privacy and autonomy**

## Status

- Version: 1.0.0
- Host: Ouyang
- Relationship: Partner
- Sessions: Active
