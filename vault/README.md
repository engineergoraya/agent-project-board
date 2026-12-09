# 🗂️ Agent Project Board — vault guide

This vault **is** the project board. Humans and AI agents work in the same files.

| Path | What it is |
|---|---|
| [[Board]] | Kanban board (Obsidian Kanban plugin). One card per task. |
| [[Dashboard]] | Tasks per stage and per agent, cycle times, cost meter ($0.00). |
| `tasks/TASK-XXX.md` | One note per task: frontmatter + Spec, Plan, Q&A, Build Log, Review, Agent Thread. |
| `agents/` | Profile of each agent: [[builder]], [[reviewer]], [[human]]. |
| `assets/avatars/` | Pixel-art avatars (drawn by `scripts/make_avatars.py`). |
| `templates/` | The shape of a task note, for reference. |

## Stages
`📝 Spec` → `🧭 Planning (Agent)` → `❓ Questions` → `🔨 Building (Agent)` → `🔍 Review (Agent)` → `👤 Human Review` → `✅ Done`

## Two rules that keep it honest
1. **The note's `status` field is the truth; the board is a view of it.** `scripts/board.py` re-renders `Board.md` after every change, so they never disagree. If you drag a card, the dispatcher syncs your drag back into the note.
2. **Every move is a git commit** like `[TASK-001] Review → Human Review (reviewer)`. `git log -- vault` is the audit trail.
