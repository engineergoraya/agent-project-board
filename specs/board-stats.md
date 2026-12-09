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
