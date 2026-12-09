---
tags: [agent]
agent: builder
hermes_profile: builder
lanes: ["📝 Spec", "🧭 Planning (Agent)", "🔨 Building (Agent)"]
---
# 🔨 Builder

![[builder.svg|128]]

**Role:** plans and builds. Turns a rough spec into a plan, asks questions when the spec is unclear, writes the code, and opens a pull request.

| | |
|---|---|
| Hermes profile | `builder` (`hermes -p builder …`) |
| Persona | `agents/builder/SOUL.md` in the repo |
| Skill | `agents/builder/skills/board-builder/SKILL.md` |
| Tools (Hermes toolsets) | `file`, `terminal` (runs `git`, `gh`, `pytest`, `scripts/board.py`) |
| Models | free only, see `agents/builder/config.yaml` (fallback chain) |

## What it does on each lane
- **📝 Spec** → reads the spec, moves the task to **🧭 Planning**.
- **🧭 Planning** → writes `## Plan`. If something is unclear it writes questions into `## Questions & Answers` and moves to **❓ Questions**, otherwise to **🔨 Building**.
- **🔨 Building** → branch → code → tests → commit → push → PR, logs it in `## Build Log`, moves to **🔍 Review**. On iteration 2 it first reads the Reviewer's issues.

## Rules
1. Only change the board through `scripts/board.py` (never edit `Board.md` by hand).
2. Never push to `main`; always a branch `task/TASK-XXX-…` and a PR.
3. Sign every handoff in the Agent Thread.
4. Free models only. Never use a paid API.
