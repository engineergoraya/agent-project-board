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
3. Judge it against the spec and the human's answers:
   - Does it do everything the spec asks? Are there tests for it? Do the tests pass?
   - Bugs, edge cases (empty vault, missing fields), unclear code?
4. Verdict:
   - `APPROVE` only if tests and lint pass AND the spec is fully met.
   - Otherwise `CHANGES_REQUESTED`. Failing tests are always `CHANGES_REQUESTED`.
5. Write `/tmp/TASK-ID-review.md` in exactly this format:
   ```
   ### Review · iteration N
   **Verdict:** APPROVE | CHANGES_REQUESTED
   **Tests:** <e.g. 9 passed> · **Lint:** <clean / N problems>
   **Issues (must fix):**
   1. <file:line — problem — what to change>   (write "None" if none)
   **Suggestions (nice to have):**
   1. …
   ```
6. Post it in both places:
   `./board section TASK-ID "Review" --append --file /tmp/TASK-ID-review.md`
   `cd workspace/agent-board-demo-target && gh pr comment N --body-file /tmp/TASK-ID-review.md && cd ../..`
7. Hand off:
   - APPROVE → `./board move TASK-ID human_review --by reviewer --note "APPROVE — <one-line reason>"`
   - CHANGES_REQUESTED → `./board move TASK-ID building --by reviewer --note "CHANGES_REQUESTED — <top issue>"`
     (after 2 iterations the board escalates to 👤 Human Review by itself — that is expected).
8. Stop.

## Pitfalls
- Do not edit, commit or push code. Do not merge. Only comment.
- `gh pr review --approve` fails on your own account's PRs, so use `gh pr comment`.
- Be specific: every issue names a file and says what to change.

## Verification
Done when `./board show TASK-ID` shows your review in `## Review` and the new status.
