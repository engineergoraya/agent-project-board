# Architecture

## The picture

```mermaid
flowchart LR
    subgraph Obsidian["🗂️ Obsidian vault (the board)"]
        Board["Board.md<br/>Kanban lanes"]
        Notes["tasks/TASK-001.md<br/>frontmatter + Spec · Plan · Q&A ·<br/>Build Log · Review · Agent Thread"]
        Dash["Dashboard.md<br/>stats · cycle time · $0.00"]
    end

    Human(("👤 Human"))
    BoardPy["scripts/board.py<br/>move · section · thread<br/>🔒 lock · re-render · git commit"]
    Dispatcher["orchestrator/dispatch.py<br/>watches stages,<br/>wakes the right agent"]

    subgraph Hermes["⚕️ Hermes Agent v1.0.0 (profiles)"]
        Builder["🔨 builder<br/>SOUL.md + board-builder skill<br/>tools: file, terminal"]
        Reviewer["🦉 reviewer<br/>SOUL.md + board-reviewer skill<br/>tools: file, terminal"]
        Gateway["Telegram gateway<br/>(builder profile)"]
    end

    subgraph LLMs["🆓 Free models (Hermes fallback_providers)"]
        OR["OpenRouter :free<br/>(if key set)"]
        Gem["Gemini free tier<br/>3.5-flash → 3.1-flash-lite"]
        Oll["Ollama local<br/>qwen3:8b"]
    end

    subgraph GitHub["🐙 GitHub (free)"]
        PR["agent-board-demo-target<br/>branch → Pull Request → CI"]
        Pages["GitHub Pages<br/>Quartz site of the vault"]
    end

    Telegram(("📱 Telegram"))

    Human -- "writes spec · drags cards" --> Obsidian
    Notes -- "status changes" --> Dispatcher
    Dispatcher -- "hermes -p builder -z" --> Builder
    Dispatcher -- "hermes -p reviewer -z" --> Reviewer
    Builder -- "./board …" --> BoardPy
    Reviewer -- "./board …" --> BoardPy
    BoardPy -- "writes" --> Obsidian
    Builder -- "git push · gh pr create" --> PR
    Reviewer -- "gh pr diff · pytest · gh pr comment" --> PR
    Builder -.-> OR -.-> Gem -.-> Oll
    Reviewer -.-> OR
    Dispatcher -- "hermes send (questions)" --> Telegram
    Telegram -- "human's answer" --> Gateway
    Gateway -- "./board section … Q&A" --> BoardPy
    Obsidian -- "GitHub Actions" --> Pages
```

## The pieces, in plain words

| Piece | What it is | Why it exists |
|---|---|---|
| **Vault** (`vault/`) | Plain markdown files opened in Obsidian. | Humans and agents share ONE board. No database, no copy-paste. |
| **Task note** (`vault/tasks/TASK-001.md`) | Frontmatter (`status`, `assignee`, `iteration`, `pr_url`, `model_used`, `tokens_used`, `cost_usd`, `history`) + 6 sections. | Everything about a task lives in one readable place. |
| **`Board.md`** | Obsidian Kanban plugin file, re-rendered from the notes. | The note's `status` is the truth; the board is a view of it, so they can't disagree. |
| **`scripts/board.py`** | The only way the board changes. Checks legal moves + who may move, takes a file lock, updates the note, re-renders board + dashboard, `git commit`s. | LLMs decide *what*; deterministic code does *how*. Free models can't corrupt the board. |
| **Hermes profiles** `builder`, `reviewer` | Two separate Hermes agents (`~/.hermes/profiles/<name>/`), each with its own `SOUL.md` persona, `config.yaml`, skill and sessions. Installed from `agents/` by `make agents`. | Distinct roles with distinct instructions. That's what makes the handoffs real. |
| **Skills** (`agents/*/skills/*/SKILL.md`) | Hermes skill files: step-by-step procedure per stage with exact commands. | Small free models follow a clear recipe much better than a vague goal. |
| **Dispatcher** (`orchestrator/dispatch.py`) | A loop: sync human drags → for each task, pick the agent for its lane → `hermes -p <agent> --usage-file … --skills <skill> -z "…"` → log model/tokens/cost in the note. Per-task lock. | Hermes runs agents; something must decide *when*. Faster and more visible than Hermes cron (60 s tick). |
| **Fallback chain** | Hermes `fallback_providers` in each profile: OpenRouter `:free` → Gemini free → Gemini Flash-Lite free → Ollama local. | Free tiers rate-limit. Hermes switches model on 429/5xx automatically; the note records which model ran. |
| **Questions** | Builder moves the task to ❓ and writes questions; dispatcher sends them with `hermes send --to telegram`; your Telegram reply reaches the builder's Hermes gateway, which writes it into the note and ticks `- [x] answered`. No Telegram → you answer in the note. | Human-in-the-loop like the Notion keynote, without leaving the board. |
| **Git history** | Every move = one commit `[TASK-001] Review → Human Review (reviewer)`. | Audit trail proving the agents did the handoffs themselves. |
| **Quartz + Pages** | GitHub Action builds a website from `vault/` (secret scan first). | A hosted link for the examiner, free. |

## One stage change, step by step
1. Dispatcher sees `TASK-001` has `status: review`.
2. It takes the task lock and runs `hermes -p reviewer --usage-file runs/….usage.json -t file,terminal,skills --skills board-reviewer -z "…TASK-001…"`.
3. Hermes loads the reviewer's `SOUL.md` + skill, calls a free model, which uses the terminal tool:
   `gh pr diff 1` → `pytest` → `ruff` → writes the review → `./board section … Review` → `gh pr comment` → `./board move TASK-001 human_review --by reviewer --note "APPROVE …"`.
4. `board.py` checks the reviewer may move out of 🔍 Review, updates the note, re-renders `Board.md`, commits `[TASK-001] Review → Human Review (reviewer)`.
5. Dispatcher reads the usage report and appends `⚙️ dispatcher — ran 🦉 reviewer … model gemini/gemini-3.5-flash · 41,203 tokens · $0.00` to the Agent Thread.
6. Obsidian shows the card in 👤 Human Review. You read the PR, merge it, and drag the card to ✅ Done.

## Safety
- Agents run unattended (`approvals.mode: off`), but each profile has **deny rules** Hermes enforces before anything runs: no force-push, no push to `main`, no `gh pr merge`, no `gh api`, no `sudo`, no `curl | sh`.
- Only a human can move a task out of 👤 Human Review (enforced in `board.py`).
- Keys live only in `.env` (gitignored); each profile gets a chmod-600 copy (macOS blocks the background gateway from following links into protected folders). The Pages build fails if anything key-shaped appears in the vault.
