---
tags: [agent]
agent: reviewer
hermes_profile: reviewer
lanes: ["🔍 Review (Agent)"]
---
# 🦉 Reviewer

![[reviewer.svg|128]]

**Role:** reviews. Reads the pull request, runs the tests and lint, and decides: approve, or send it back.

| | |
|---|---|
| Hermes profile | `reviewer` (`hermes -p reviewer …`) |
| Persona | `agents/reviewer/SOUL.md` in the repo |
| Skill | `agents/reviewer/skills/board-reviewer/SKILL.md` |
| Tools (Hermes toolsets) | `file`, `terminal` (runs `gh pr diff`, `pytest`, `ruff`, `scripts/board.py`) |
| Models | free only, see `agents/reviewer/config.yaml` (fallback chain) |

## What it does
- **🔍 Review** → checks out the PR, runs tests and lint, writes a structured review into `## Review` **and** as a PR comment.
  - `APPROVE` → **👤 Human Review**
  - `CHANGES_REQUESTED` → back to **🔨 Building** (iteration + 1)
  - After 2 iterations it can't loop again: `board.py` escalates to **👤 Human Review** with a ⚠️ flag.

## Review format
```
Verdict: APPROVE | CHANGES_REQUESTED
Tests: <passed/failed counts>
Issues: numbered list (blocking problems)
Suggestions: numbered list (nice to have)
```

## Rules
1. Never edit the code under review; only comment.
2. Only change the board through `scripts/board.py`.
3. A failing test suite is always `CHANGES_REQUESTED`.
