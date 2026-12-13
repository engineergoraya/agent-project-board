---
id: TASK-001
title: Add board-stats CLI command
status: planning
assignee: builder
priority: high
created: '2026-12-13T06:20:04'
updated: '2026-12-13T06:21:22'
iteration: 0
pr_url: ''
model_used: ''
tokens_used: 0
cost_usd: 0
escalated: false
history:
- 2026-12-13T06:20:04 | new → spec | human
- 2026-12-13T06:21:22 | spec → planning | builder
tags:
- task
---

# TASK-001 · Add board-stats CLI command

## Spec
Add a `board-stats` command to the `boardtools` CLI in the **agent-board-demo-target** repo.

It reads an agent-board vault (`--vault PATH`, default `vault`) — the same task notes
`boardtools list` already reads — and prints:

1. **Tasks per stage**: every stage in board order (`spec` … `done`), including stages with 0 tasks.
2. **Tasks per agent**: count by `assignee` (builder, reviewer, human).
3. **Average cycle time**: computed from each task's `history` lines
   (`<iso time> | <from> → <to> | <who>`). Tasks that never finished are left out.

Acceptance criteria
- `python -m boardtools board-stats --vault <path>` works on a real vault and on an empty one.
- Unit tests for all three numbers, including an empty vault and a task with no history.
- Existing tests and `ruff check .` still pass.

Open questions
- Should cycle time be measured until the task reaches **human_review** or until **done**?
- Should the output be a plain-text table, or also offer `--json`?

## Plan
_(🔨 builder writes the plan here)_

## Questions & Answers
_(open questions and the human's answers)_

## Build Log
_(🔨 builder logs branch, commits and the PR here)_

## Review
_(🦉 reviewer writes the verdict here)_

## Agent Thread
- **2026-12-13 06:20** · 👤 **human** — Created task in `📝 Spec`
- **2026-12-13 06:21** · 🔨 **builder** — `📝 Spec` → `🧭 Planning (Agent)` — Picked up the spec

