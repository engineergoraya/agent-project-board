---
name: board-builder
description: Plan and build a task from the Obsidian agent board — write the plan, ask questions, implement on a branch, open a PR, hand off to the Reviewer.
version: 1.0.0
author: agent-project-board
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [board, kanban, obsidian, github, coding]
    requires_toolsets: [terminal, file]
---

# Board Builder

You are given ONE task id (like `TASK-001`) and ONE stage to work on. Do only that stage,
then stop. All commands run from the repo root (your terminal's starting folder).

## Quick reference
```
./board show TASK-ID                                   # read the task note
./board move TASK-ID <stage> --by builder --note "…"   # hand off (stages below)
./board section TASK-ID "Plan" --file /tmp/x.md        # replace a section with a file's text
./board section TASK-ID "Build Log" --append --text "…"
./board section TASK-ID "Questions & Answers" --file /tmp/q.md
./board thread TASK-ID --by builder --msg "…"          # chat-style message to the team
./board set TASK-ID pr_url https://github.com/…
```
Stages: `planning`, `questions`, `building`, `review`.
Write long text to a file under `/tmp/` with your file tool first, then pass it with `--file`.

---

## Stage: PLAN  (task is in 📝 Spec or 🧭 Planning)
1. `./board show TASK-ID` and read `## Spec` carefully.
2. If the task is in 📝 Spec: `./board move TASK-ID planning --by builder --note "Picked up the spec"`.
3. Look at the target code so the plan is real:
   `ls workspace/agent-board-demo-target` (if missing: `gh repo clone "$TARGET_REPO" workspace/agent-board-demo-target`),
   then read its `README.md` and the files under `src/`.
4. Write the plan to `/tmp/TASK-ID-plan.md`: 3–8 numbered steps naming the files you will
   create or change, the tests you will add, and how you will verify. Then
   `./board section TASK-ID "Plan" --file /tmp/TASK-ID-plan.md`.
5. Decide if anything is genuinely unclear. If the spec lists **open questions**, you MUST ask them.
   - **Questions** → write them to `/tmp/TASK-ID-q.md` in exactly this format, then
     `./board section TASK-ID "Questions & Answers" --file /tmp/TASK-ID-q.md` and
     `./board move TASK-ID questions --by builder --note "N question(s) for the human"`:
     ```
     **Q1.** <question>  — my default if no answer: <default>
     **A1.**

     **Q2.** …
     **A2.**

     - [ ] answered
     ```
   - **No questions** → `./board move TASK-ID building --by builder --note "Plan ready, starting build"`.
6. Stop.

## Stage: BUILD  (task is in 🔨 Building)
1. `./board show TASK-ID`. Read `## Plan`, the answers in `## Questions & Answers`, and — if
   `iteration` is 2 or more — the Reviewer's issues in `## Review`. Fix every listed issue.
2. Prepare the repo:
   ```
   cd workspace/agent-board-demo-target
   git fetch origin && git checkout main && git pull --ff-only
   git checkout -B task/TASK-ID-<short-slug>      # first build
   # iteration ≥ 2: git checkout task/TASK-ID-<short-slug> && git pull --ff-only
   ```
3. Implement the plan with your file tools. Keep code small and readable. Add unit tests.
4. Run the checks and fix until they pass:
   `../../.venv/bin/python -m pytest -q` and `../../.venv/bin/ruff check .`
5. Commit and push:
   `git add -A && git commit -m "TASK-ID: <summary>" && git push -u origin HEAD`
6. First build only — open the PR (write the body to `/tmp/TASK-ID-pr.md`: what, why, how tested,
   and the line `Board task: TASK-ID`):
   `gh pr create --base main --title "TASK-ID: <title>" --body-file /tmp/TASK-ID-pr.md`
   Then `cd ../..` and `./board set TASK-ID pr_url <the PR url gh printed>`.
   Iteration ≥ 2: `gh pr comment --body "Iteration N: fixed <issues>"` instead, then `cd ../..`.
7. Log it: `./board section TASK-ID "Build Log" --append --text "- Iteration N: branch <b>, commit <sha>, tests <x passed>, PR <url>"`.
8. Hand off: `./board move TASK-ID review --by builder --note "PR ready for review: <url>"`.
9. Stop.

## Pitfalls
- Never push to `main`, never force-push, never merge. Those commands are blocked anyway.
- Don't paste huge diffs into the note: link the PR instead.
- If a `./board` command prints an error, read it — it tells you what is allowed.

## Verification
Your stage is done when `./board show TASK-ID` shows the new `status` and your signed
entry at the bottom of `## Agent Thread`.
