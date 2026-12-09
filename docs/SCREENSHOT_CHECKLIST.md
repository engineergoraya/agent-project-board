# 📸 Screenshot checklist

Take these during one clean `make demo` run. Name the files as listed and save them in
`docs/screenshots/`. The presentation outline refers to these names.

**Before you start:** Obsidian open on `vault/`, with `Board.md` in Kanban view on the left and the
task note on the right (drag a tab to split). Terminal 1 runs `make watch`, terminal 2 runs `make demo`.
Use light theme and about 110% zoom so the text is readable in a PDF.

## A · The setup (before the run)
| # | File | When | What must be visible |
|---|---|---|---|
| A1 | `A1-vault-tree.png` | Before the run | Obsidian file explorer: `Board.md`, `Dashboard.md`, `tasks/`, `agents/`, `README.md` |
| A2 | `A2-board-empty.png` | Right after `make reset` | Kanban view with all 7 lanes, empty |
| A3 | `A3-agent-builder.png` | Any time | `agents/builder.md` rendered, with the avatar |
| A4 | `A4-agent-reviewer.png` | Any time | `agents/reviewer.md` rendered, with the avatar |
| A5 | `A5-hermes-profiles.png` | Any time | Terminal: `hermes profile list`, then `hermes -p builder fallback check` |
| A6 | `A6-skill-file.png` | Any time | Editor showing `agents/builder/skills/board-builder/SKILL.md` (frontmatter + procedure) |

## B · The task journey: one screenshot per stage
For each row, take **two** shots: the board (card in that lane) and the task note (the section that
changed + the bottom of the Agent Thread). Name them `B1a`/`B1b` and so on.

| # | Stage | When | Note section to show |
|---|---|---|---|
| B1 | 📝 **Spec** | Right after `make demo` prints `TASK-001` | `## Spec` + frontmatter (status `spec`, assignee `builder`) |
| B2 | 🧭 **Planning (Agent)** | Card jumps to Planning (watch terminal) | Thread: `🔨 builder — Spec → Planning` |
| B3 | ❓ **Questions** | Card in Questions | `## Plan` filled in + `## Questions & Answers` with Q1/Q2 |
| B3c | ❓ Telegram | Questions arrive on your phone | Telegram chat with the questions (and later your reply) |
| B4 | 🔨 **Building (Agent)** | After you answer | Q&A with your answers + `- [x] answered`; thread shows dispatcher move |
| B4c | 🔨 GitHub branch | While building | Terminal `make watch`, Builder running |
| B5 | 🔍 **Review (Agent)** | Card in Review | `## Build Log` with branch/commit/PR + `pr_url` in frontmatter |
| B5c | 🔍 The PR | Same moment | GitHub PR page (description, files changed, CI check) |
| B6 | 🔍 → 🔨 (if it happens) | Reviewer requested changes | `## Review` with `CHANGES_REQUESTED`, card back in Building, `iter 2` |
| B7 | 👤 **Human Review** | `make demo` ends | `## Review` with `APPROVE`; frontmatter `model_used`, `tokens_used`, `cost_usd: 0` |
| B7c | 👤 PR review comment | Same moment | The Reviewer's comment on the PR |
| B8 | ✅ **Done** | After you merge the PR and drag the card | Board with card in Done; thread `👤 human — Human Review → Done` |

## C · Proof and extras
| # | File | When | What must be visible |
|---|---|---|---|
| C1 | `C1-agent-thread.png` | After Done | The whole `## Agent Thread`: the chat-style history of handoffs |
| C2 | `C2-git-audit.png` | After Done | Terminal: `git log --oneline -- vault` (commits like `[TASK-001] Review → Human Review (reviewer)`) |
| C3 | `C3-dashboard.png` | After Done | `Dashboard.md`: per stage, per agent, cycle time, **💰 $0.00** |
| C4 | `C4-watch.png` | Mid-run | `make watch` terminal with lanes + thread + git log |
| C5 | `C5-dispatcher-log.png` | Mid-run | `make demo` terminal: `▶ TASK-001: 🔨 builder BUILD` … `■ … now in 🔍 Review` |
| C6 | `C6-usage-free.png` | After run | `orchestrator/runs/*.usage.json` showing the free model + tokens |
| C7 | `C7-quartz-site.png` | After push | The hosted Quartz site (GitHub Pages) |
| C8 | `C8-github-repo.png` | After push | The repo README on GitHub |
| C9 | `C9-tests.png` | Any time | `make test` → all passed |
