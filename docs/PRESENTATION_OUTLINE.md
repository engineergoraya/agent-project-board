# Presentation outline (PDF)

About 14 slides. Each slide lists its **title**, the **content**, the **screenshots** (names from
[SCREENSHOT_CHECKLIST.md](SCREENSHOT_CHECKLIST.md)) and **what to say**.
Style tip: one idea per slide, large screenshots, the stage emoji as visual anchors.

---

### 1 · Title
**Agent Project Board: one Obsidian board, two Hermes agents, $0**
Your name · idiaz.io internship assignment · 13 Dec 2026 · avatars of 🔨 Builder, 🦉 Reviewer, 👤 Human.
Links: GitHub repo · hosted vault (Quartz).

### 2 · The idea in one picture
The Mermaid diagram from `docs/ARCHITECTURE.md` (export as PNG from GitHub or mermaid.live).
Say: "The vault is the board. Agents read and write it themselves through Hermes. A small dispatcher
decides who runs when. Every handoff is a git commit."

### 3 · The board (Obsidian)
Screens: **A2** (empty board, 7 lanes), **A1** (vault tree).
- Lanes: 📝 Spec → 🧭 Planning → ❓ Questions → 🔨 Building → 🔍 Review → 👤 Human Review → ✅ Done
- One note per task: frontmatter + Spec / Plan / Q&A / Build Log / Review / Agent Thread
- The note's `status` is the truth and `Board.md` is re-rendered from it, so the two never drift. Dragging a card is synced back.

### 4 · The agents
Screens: **A3**, **A4**.
Table: role, lanes, tools, can't-do (from README). Rules: only a human approves; max 2 review rounds, then escalate.

### 5 · How they connect through Hermes
Screens: **A5** (profiles + fallback check), **A6** (SKILL.md).
- Each agent is a **Hermes profile** (own config, `SOUL.md` persona, skill, sessions)
- The dispatcher runs `hermes -p builder --usage-file … -t file,terminal,skills --skills board-builder -z "…"`
- Agents use Hermes's terminal tool to run `./board move …` and `gh pr create` / `gh pr diff`
- `board.py` = lock + rules + re-render + git commit. "The LLM decides what; code does how."

### 6–12 · Task journey: TASK-001 "Add board-stats CLI command" (one slide per stage)
Each slide: board screenshot on the left, note screenshot on the right, one sentence on top.
| Slide | Stage | Screens | Sentence |
|---|---|---|---|
| 6 | 📝 Spec | B1a, B1b | "I created the task from a spec file. That's the only thing I typed." |
| 7 | 🧭 Planning | B2a, B2b | "The dispatcher woke the Builder. It read the target repo and wrote a plan into the note." |
| 8 | ❓ Questions | B3a, B3b, B3c | "The spec had open questions, so the Builder asked me on Telegram instead of guessing." |
| 9 | 🔨 Building | B4a, B4b | "My answer landed in the note automatically, and the Builder implemented it on a branch with tests." |
| 10 | 🔍 Review | B5a, B5b, B5c (+B6 if a loop happened) | "The Builder opened a real PR and handed off. The Reviewer ran pytest and ruff and read the diff." |
| 11 | 👤 Human Review | B7a, B7b, B7c | "Approved, with the review in the note and on the PR. Only a human can move it further." |
| 12 | ✅ Done + proof | B8, C1, C2 | "I merged and dragged the card. The thread and the git log show every handoff: no copy-paste." |

### 13 · Cost and tools
Screens: **C3** (dashboard with 💰 $0.00), **C6** (usage report).
Cost table from the README (everything $0). Free model chain: OpenRouter `:free` → Gemini free tier →
Ollama local, with Hermes `fallback_providers` switching automatically on rate limits. Tokens per run are logged in the note.
Note: "Claude Code was used as a development tool; the runtime is $0."

### 14 · Creative extras
Screens: **C4** (live monitor), **C7** (Quartz site), the avatars.
- `make demo` / `make reset`: the whole journey in one command
- `make watch`: live terminal board (rich)
- Dashboard: cycle time per stage, per-agent handoffs, cost meter
- Telegram human-in-the-loop through the Hermes gateway
- Guardrails: role rules in `board.py`, Hermes deny rules, escalation after 2 iterations, a secret scan before publishing
- Original pixel avatars drawn from ASCII grids (`scripts/make_avatars.py`)
- Tests for the board rules and the dispatcher using a fake Hermes (**C9**)

### 15 · What I'd do next
- Run several tasks in parallel (per-task locks are already there)
- A third "specialist" agent that can be tagged in from ❓ Questions (like the keynote's user-feedback agent)
- An Obsidian MCP server so agents could use the board as native tools
- Webhook trigger instead of polling; auto-merge after human approval
- Track real per-stage token budgets and cap them

---
**Demo-call cheat sheet:** `make watch` + `make demo` side by side. Show the card moving, open the
note at each stage, answer the question on Telegram, open the PR, then show `git log -- vault`.
