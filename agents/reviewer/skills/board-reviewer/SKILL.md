---
name: board-reviewer
description: Review the pull request of a task on the Obsidian agent board — run tests and lint, read the diff, post a structured verdict to the note and the PR, hand off.
version: 1.0.0
author: agent-project-board
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [board, kanban, obsidian, github, code-review]
    requires_toolsets: [terminal, file]
---

# Board Reviewer

You are given ONE task id that is in 🔍 Review. Review its pull request, record a verdict,
hand off, then stop. All commands run from the repo root.

## Quick reference
```
./board show TASK-ID
./board section TASK-ID "Review" --append --file /tmp/TASK-ID-review.md
./board move TASK-ID human_review --by reviewer --note "APPROVE — …"
./board move TASK-ID building --by reviewer --note "CHANGES_REQUESTED — …"
```

## Procedure
1. `./board show TASK-ID`. Note `pr_url`, `iteration`, the `## Spec`, the `## Plan` and the answers.
2. Check out the PR (`N` = number at the end of `pr_url`):
   ```
   cd workspace/agent-board-demo-target
   git fetch origin && gh pr checkout N && git pull --ff-only
   gh pr diff N
   ../../.venv/bin/python -m pytest -q
   ../../.venv/bin/ruff check .
   cd ../..
   ```
3. **Try the feature yourself** like a user would, e.g. for a CLI command:
   `cd workspace/agent-board-demo-target && PYTHONPATH=src ../../.venv/bin/python -m boardtools <command> --vault ../../vault; cd ../..`
   Also try an edge case (an empty folder as the vault, a missing field).
4. **Checklist.** Go through EVERY line of the spec's "Acceptance criteria", EVERY item the spec
   lists (e.g. each stage, each agent name), and EVERY answer in `## Questions & Answers`.
   Mark each one ✅ or ❌ with evidence (a file/function name, a test name, or the output you saw).
   Look hard for things the spec names that the output leaves out.
5. Verdict:
   - `APPROVE` only if tests and lint pass AND every checklist line is ✅.
   - Otherwise `CHANGES_REQUESTED` (any ❌, failing tests or lint errors).
6. Write `/tmp/TASK-ID-review.md` in exactly this format (always give at least one suggestion):
   ```
   ### Review · iteration N
   **Verdict:** APPROVE | CHANGES_REQUESTED
   **Tests:** <e.g. 9 passed> · **Lint:** <clean / N problems>
   **Checklist:**
   - ✅ <criterion> — <evidence>
   - ❌ <criterion> — <what is missing>
   **Issues (must fix):**
   1. <file:function — problem — what to change>   (write "None" if none)
   **Suggestions (nice to have):**
   1. …
   ```
7. Post it in both places:
   `./board section TASK-ID "Review" --append --file /tmp/TASK-ID-review.md`
   `cd workspace/agent-board-demo-target && gh pr comment N --body-file /tmp/TASK-ID-review.md && cd ../..`
8. Hand off:
   - APPROVE → `./board move TASK-ID human_review --by reviewer --note "APPROVE — <one-line reason>"`
   - CHANGES_REQUESTED → `./board move TASK-ID building --by reviewer --note "CHANGES_REQUESTED — <top issue>"`
     (after 2 iterations the board escalates to 👤 Human Review by itself — that is expected).
9. Stop.

## Pitfalls
- Do not edit, commit or push code. Do not merge. Only comment.
- `gh pr review --approve` fails on your own account's PRs, so use `gh pr comment`.
- Be specific: every issue names a file and says what to change.

## Verification
Done when `./board show TASK-ID` shows your review in `## Review` and the new status.
