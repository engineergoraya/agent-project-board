---
id: TASK-001
title: Add board-stats CLI command
status: human_review
assignee: human
priority: high
created: '2026-12-10T05:12:06'
updated: '2026-12-10T05:24:17'
iteration: 1
pr_url: https://github.com/engineergoraya/agent-board-demo-target/pull/1
model_used: openrouter/nvidia/nemotron-3-ultra-550b-a55b:free, gemini/gemini-3.5-flash,
  gemini/gemini-3.1-flash-lite
tokens_used: 1605192
cost_usd: 0
escalated: false
history:
- 2026-12-10T05:12:06 | new → spec | human
- 2026-12-10T05:12:13 | spec → planning | builder
- 2026-12-10T05:13:39 | planning → questions | builder
- 2026-12-10T05:14:00 | questions → building | dispatcher
- 2026-12-10T05:20:20 | building → review | builder
- 2026-12-10T05:22:35 | review → human_review | reviewer
- 2026-12-10T05:23:12 | human_review → review | human
- 2026-12-10T05:24:17 | review → human_review | reviewer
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
1. **Add `board-stats` subcommand to `src/boardtools/cli.py`**
   - Add a new `cmd_stats(vault: Path) -> int` function that computes and prints the three statistics.
   - Register the subcommand under the existing argument parser with `--vault` argument (default `Path("vault")`).

2. **Implement statistics computation in `src/boardtools/vault.py` (or a new `stats.py` module)**
   - `tasks_per_stage(tasks)`: return dict mapping each stage in `STAGES` order to count (include 0 counts).
   - `tasks_per_agent(tasks)`: return dict mapping assignee (`builder`, `reviewer`, `human`) to count.
   - `average_cycle_time(tasks)`: compute average minutes from assignment (`new`) to first arrival in `human_review` (per spec's open question, default to `human_review`); skip tasks that never reached `human_review`.

3. **Add `--json` output option** (per open question, default to plain-text table, add `--json` flag).
   - If `--json`, emit a JSON object with the three sections.
   - Otherwise, print a readable plain-text table (similar style to `board.py`'s dashboard).

4. **Unit tests in `tests/test_stats.py`**
   - Test empty vault → all counts zero, cycle time `null`/`—`.
   - Test vault with tasks in various stages, assignees.
   - Test task with no history (should be excluded from cycle time).
   - Test task that never reaches `human_review` (excluded from cycle time).
   - Test `--json` output structure.

5. **Run existing tests and linter**
   - `python -m pytest -q` — all tests pass.
   - `ruff check .` — no new lint errors.

6. **Manual verification**
   - Run `python -m boardtools board-stats --vault /path/to/real/vault` on the main repo's vault.
   - Run on an empty temp vault.

## Questions & Answers
**Q1.** Should cycle time be measured until the task reaches **human_review** or until **done**?  — my default if no answer: human_review (matching board.py's cycle_minutes)

**A1.** human_review — that is when the agents' work is finished.

**Q2.** Should the output be a plain-text table, or also offer `--json`?  — my default if no answer: plain-text table with optional `--json` flag

**A2.** Plain-text table by default, plus an optional `--json` flag.

- [x] answered

## Build Log
- Iteration 1: branch task/TASK-001-board-stats, commit 54f0e96, tests 17 passed, PR https://github.com/engineergoraya/agent-board-demo-target/pull/1

## Review
### Review · iteration 1
**Verdict:** APPROVE
**Tests:** 17 passed · **Lint:** clean
**Issues (must fix):**
None

**Suggestions (nice to have):**
None
### Review · iteration 1
**Verdict:** APPROVE
**Tests:** 17 passed · **Lint:** clean
**Checklist:**
- ✅ `python -m boardtools board-stats --vault <path>` works on a real vault and on an empty one — Verified via terminal commands.
- ✅ Unit tests for all three numbers, including an empty vault and a task with no history — Verified via test output and test file `tests/test_stats.py`.
- ✅ Existing tests and `ruff check .` still pass — Verified via terminal output.
**Issues (must fix):**
None

**Suggestions (nice to have):**
None

## Agent Thread
- **2026-12-10 05:12** · 👤 **human** — Created task in `📝 Spec`
- **2026-12-10 05:12** · 🔨 **builder** — `📝 Spec` → `🧭 Planning (Agent)` — Picked up the spec
- **2026-12-10 05:13** · 🔨 **builder** — `🧭 Planning (Agent)` → `❓ Questions` — 2 question(s) for the human
- **2026-12-10 05:13** · ⚙️ **dispatcher** — ran 🔨 builder (PLAN) via Hermes · model `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` · 364,865 tokens · 21 calls · $0.00 · 1.6 min · ok
- **2026-12-10 05:13** · ⚙️ **dispatcher** — 📨 questions sent to the human via the task note (answer there and tick `- [x] answered`)
- **2026-12-10 05:13** · 👤 **human** — (rehearsal) answered in the note: accepted the Builder's defaults
- **2026-12-10 05:14** · ⚙️ **dispatcher** — `❓ Questions` → `🔨 Building (Agent)` — Human answered the questions — back to the Builder
- **2026-12-10 05:20** · 🔨 **builder** — `🔨 Building (Agent)` → `🔍 Review (Agent)` — PR ready for review: https://github.com/engineergoraya/agent-board-demo-target/pull/1
- **2026-12-10 05:20** · ⚙️ **dispatcher** — ran 🔨 builder (BUILD) via Hermes · model `gemini/gemini-3.5-flash` · 1,066,281 tokens · 45 calls · $0.00 · 6.6 min · ok
- **2026-12-10 05:22** · 🦉 **reviewer** — `🔍 Review (Agent)` → `👤 Human Review` — APPROVE — The board-stats implementation meets all spec requirements, is fully covered by new tests, and passes all checks.
- **2026-12-10 05:22** · ⚙️ **dispatcher** — ran 🦉 reviewer (REVIEW) via Hermes · model `gemini/gemini-3.1-flash-lite` · 65,897 tokens · 6 calls · $0.00 · 1.9 min · ok
- **2026-12-10 05:23** · 👤 **human** — `👤 Human Review` → `🔍 Review (Agent)` — (rehearsal) re-review with the improved reviewer skill
- **2026-12-10 05:24** · 🦉 **reviewer** — `🔍 Review (Agent)` → `👤 Human Review` — APPROVE — The board-stats implementation meets all spec requirements, is fully covered by new tests, and passes all checks.
- **2026-12-10 05:24** · ⚙️ **dispatcher** — ran 🦉 reviewer (REVIEW) via Hermes · model `gemini/gemini-3.1-flash-lite` · 108,149 tokens · 8 calls · $0.00 · 1.1 min · ok

