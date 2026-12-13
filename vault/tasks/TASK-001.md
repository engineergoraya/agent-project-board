---
id: TASK-001
title: Add board-stats CLI command
status: done
assignee: human
priority: high
created: '2026-12-13T06:20:04'
updated: '2026-12-13T21:22:50'
iteration: 1
pr_url: https://github.com/engineergoraya/agent-board-demo-target/pull/2
model_used: openrouter/nvidia/nemotron-3-ultra-550b-a55b:free, gemini/gemini-3.1-flash-lite
tokens_used: 972278
cost_usd: 0
escalated: false
history:
- 2026-12-13T06:20:04 | new → spec | human
- 2026-12-13T06:21:22 | spec → planning | builder
- 2026-12-13T06:22:59 | planning → questions | builder
- 2026-12-13T06:35:50 | questions → building | dispatcher
- 2026-12-13T06:40:17 | building → review | builder
- 2026-12-13T06:41:14 | review → human_review | reviewer
- 2026-12-13T21:22:50 | human_review → done | human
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
### Plan

1. **Add `board-stats` subcommand to `src/boardtools/cli.py`**
   - Add `--vault` argument (default `Path("vault")`) matching `list` command
   - Add `--json` flag for JSON output (answers open question #2)
   - Implement `cmd_stats(vault: Path, json_output: bool) -> int`

2. **Implement statistics computation in `src/boardtools/vault.py` (or new `stats.py`)**
   - `compute_stage_counts(tasks: list[Task]) -> dict[str, int]` — all 7 stages in order, zero-filled
   - `compute_assignee_counts(tasks: list[Task]) -> dict[str, int]` — builder, reviewer, human
   - `compute_avg_cycle_time(tasks: list[Task], until_stage: str) -> float | None`
     - Only tasks with at least one history entry and that reached `until_stage`
     - Cycle time = timestamp of first transition INTO `until_stage` minus timestamp of FIRST history entry
     - Average over all such tasks; return `None` if no qualifying tasks

3. **Wire the CLI command**
   - In `main()`, add the `board-stats` subparser and dispatch to `cmd_stats`
   - Pass the `--json` flag through

4. **Add unit tests in `tests/test_stats.py`**
   - Test all three statistics on a populated vault
   - Test empty vault (all zeros, `None` for cycle time)
   - Test task with no history (excluded from cycle time)
   - Test task that never reached the terminal stage (excluded from cycle time)
   - Test JSON output format

5. **Verify**
   - Run `python -m pytest -q` — all tests pass
   - Run `../../.venv/bin/ruff check .` — clean
   - Manual smoke test: `python -m boardtools board-stats --vault <test-vault>`

## Questions & Answers
**Q1.** Should cycle time be measured until the task reaches **human_review** or until **done**?  — my default if no answer: **human_review**
**A1.**
human_review, because that is when the agents' work is finished.
**Q2.** Should the output be a plain-text table, or also offer `--json`?  — my default if no answer: **plain-text table with optional `--json` flag**
**A2.**
Plain-text table by default, plus an optional --json flag.
- [x] answered

## Build Log
- Iteration 1: branch task/TASK-001-board-stats, commit 807ed12, tests 17 passed, PR https://github.com/engineergoraya/agent-board-demo-target/pull/2

## Review
### Review · iteration 1
**Verdict:** APPROVE
**Tests:** 17 passed · **Lint:** clean
**Checklist:**
- ✅ `python -m boardtools board-stats --vault <path>` works on real vault and empty vault — Verified via CLI smoke test on `vault` & `/tmp/empty-vault` and `test_board_stats_empty_vault`.
- ✅ Unit tests for all three numbers, including empty vault and task with no history — Verified in `tests/test_stats.py` (`test_compute_stage_counts`, `test_compute_assignee_counts`, `test_compute_avg_cycle_time_*`).
- ✅ Existing tests and `ruff check .` still pass — 17 unit tests passed in 0.03s, `ruff check .` returned clean.
- ✅ Cycle time measured until `human_review` — Implemented in `src/boardtools/stats.py:38` with default `until_stage="human_review"`.
- ✅ Plain-text table by default with optional `--json` flag — Implemented in `src/boardtools/cli.py` and verified via `--json` flag.

**Issues (must fix):**
1. None

**Suggestions (nice to have):**
1. Add a docstring to `cmd_stats` in `src/boardtools/cli.py` for consistency with `cmd_list`.

## Agent Thread
- **2026-12-13 06:20** · 👤 **human** — Created task in `📝 Spec`
- **2026-12-13 06:21** · 🔨 **builder** — `📝 Spec` → `🧭 Planning (Agent)` — Picked up the spec
- **2026-12-13 06:22** · 🔨 **builder** — `🧭 Planning (Agent)` → `❓ Questions` — 2 question(s) for the human
- **2026-12-13 06:23** · ⚙️ **dispatcher** — ran 🔨 builder (PLAN) via Hermes · model `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` · 258,970 tokens · 21 calls · $0.00 · 3.0 min · ok
- **2026-12-13 06:23** · ⚙️ **dispatcher** — 📨 questions sent to the human via the task note (answer there and tick `- [x] answered`)
- **2026-12-13 06:35** · ⚙️ **dispatcher** — `❓ Questions` → `🔨 Building (Agent)` — Human answered the questions — back to the Builder
- **2026-12-13 06:40** · 🔨 **builder** — `🔨 Building (Agent)` → `🔍 Review (Agent)` — PR ready for review: https://github.com/engineergoraya/agent-board-demo-target/pull/2
- **2026-12-13 06:40** · ⚙️ **dispatcher** — ran 🔨 builder (BUILD) via Hermes · model `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` · 588,054 tokens · 32 calls · $0.00 · 4.5 min · ok
- **2026-12-13 06:41** · 🦉 **reviewer** — `🔍 Review (Agent)` → `👤 Human Review` — APPROVE — All acceptance criteria met, tests and lint pass
- **2026-12-13 06:41** · ⚙️ **dispatcher** — ran 🦉 reviewer (REVIEW) via Hermes · model `gemini/gemini-3.1-flash-lite` · 125,254 tokens · 9 calls · $0.00 · 0.9 min · ok
- **2026-12-13 21:22** · 👤 **human** — `👤 Human Review` → `✅ Done` — PR merged, task complete

