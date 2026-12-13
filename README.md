# 🗂️ Agent Project Board

**An Obsidian Kanban board where two AI agents, a 🔨 Builder and a 🦉 Reviewer, running on the
open-source [Hermes Agent](https://github.com/NousResearch/hermes-agent) harness, pick up tasks, hand
them to each other, and deliver a reviewed GitHub pull request ready for human review.
Total cost: $0.**

<p>
<img src="vault/assets/avatars/builder.svg" width="80" alt="Builder">
<img src="vault/assets/avatars/reviewer.svg" width="80" alt="Reviewer">
<img src="vault/assets/avatars/human.svg" width="80" alt="Human">
</p>

`📝 Spec` → `🧭 Planning (Agent)` → `❓ Questions` → `🔨 Building (Agent)` → `🔍 Review (Agent)` → `👤 Human Review` → `✅ Done`

- **The board is the vault.** Each task is a markdown note. The agents read and write the notes themselves, so nothing is copy-pasted between apps.
- **Two Hermes agents with clear roles.** Each is a Hermes *profile* with its own persona (`SOUL.md`), skill (`SKILL.md`), tools and free-model fallback chain.
- **Visible handoffs.** Every move is signed in the task's `## Agent Thread` and recorded as a git commit, e.g. `[TASK-001] Review → Human Review (reviewer)`.
- **Real work.** The Builder implements the task in a separate repo ([agent-board-demo-target](https://github.com/engineergoraya/agent-board-demo-target)) and opens a PR. The Reviewer runs the tests and posts its review on the PR.

> 🌐 Hosted vault (Quartz on GitHub Pages): https://engineergoraya.github.io/agent-project-board/
>
> 📄 Presentation / write-up: [docs/Agent-Project-Board-Presentation.pdf](docs/Agent-Project-Board-Presentation.pdf) (source: `docs/presentation/`, rebuild with `docs/presentation/build.sh`). Screenshots of the real run: [docs/screenshots/](docs/screenshots/)


```mermaid
flowchart LR
    H(("👤 Human")) -- spec / drag cards --> V["🗂️ Obsidian vault<br/>Board.md + tasks/*.md"]
    V -- status changes --> D["⚙️ dispatch.py"]
    D -- "hermes -p builder" --> B["🔨 Builder"]
    D -- "hermes -p reviewer" --> R["🦉 Reviewer"]
    B & R -- "./board move/section/thread<br/>(lock + git commit)" --> V
    B -- "branch · push · gh pr create" --> G["🐙 GitHub PR"]
    R -- "gh pr diff · pytest · gh pr comment" --> G
    B & R -. "free LLMs:<br/>OpenRouter :free → Gemini free → Ollama" .-> L["🆓 models"]
    D -- "hermes send" --> T(("📱 Telegram"))
    T -- "answer" --> B
```
More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Contents
1. [What each agent does](#what-each-agent-does)
2. [How the agents connect to the board through Hermes](#how-the-agents-connect-to-the-board-through-hermes)
3. [Prerequisites](#prerequisites)
4. [Setup](#setup)
5. [Run it: `make demo`](#run-it-make-demo)
6. [Repository layout](#repository-layout)
7. [Cost: $0](#cost-0)
8. [Troubleshooting](#troubleshooting)
9. [Tools used](#tools-used)

## What each agent does

| | 🔨 Builder | 🦉 Reviewer |
|---|---|---|
| Hermes profile | `builder` | `reviewer` |
| Lanes | 📝 Spec, 🧭 Planning, 🔨 Building | 🔍 Review |
| Persona / skill | [`agents/builder/SOUL.md`](agents/builder/SOUL.md) · [`board-builder`](agents/builder/skills/board-builder/SKILL.md) | [`agents/reviewer/SOUL.md`](agents/reviewer/SOUL.md) · [`board-reviewer`](agents/reviewer/skills/board-reviewer/SKILL.md) |
| Does | Writes the plan; asks questions (→ ❓) or builds on a branch, runs tests, pushes, opens a PR, logs it, → 🔍 | Checks out the PR, runs `pytest` + `ruff`, reads the diff, writes a structured verdict in the note **and** on the PR. APPROVE → 👤, CHANGES_REQUESTED → 🔨 (iteration + 1) |
| Can't | Approve anything, push to `main`, force-push, merge | Edit code, push, merge |

After **2** review rounds a task can't loop again: `board.py` escalates it to 👤 Human Review with a ⚠️ flag. Only a human can move a task out of 👤 Human Review.

## How the agents connect to the board through Hermes

1. **Profiles.** `make agents` runs [`scripts/install_agents.py`](scripts/install_agents.py), which creates two Hermes profiles (`hermes profile create builder|reviewer`). Each lives in `~/.hermes/profiles/<name>/` and gets:
   - `config.yaml` generated from [`agents/<name>/config.yaml`](agents/builder/config.yaml): free models + `fallback_providers`, toolsets, approval deny rules, `skills.external_dirs` pointing at this repo, terminal `cwd` = this repo;
   - `SOUL.md` → symlink to the persona in this repo;
   - `.env` → a **copy** of this repo's `.env` (chmod 600). It is a copy, not a link, because macOS blocks the background gateway from reading files under `~/Desktop`/`~/Documents`. Re-run `make agents` after editing `.env`.
2. **Dispatcher.** [`orchestrator/dispatch.py`](orchestrator/dispatch.py) loops over the task notes. For a task in an agent's lane it runs, for example:
   ```bash
   hermes -p reviewer --usage-file /abs/path/orchestrator/runs/….usage.json \
          -t file,terminal,skills --skills board-reviewer -z "Use your board-reviewer skill. Task: TASK-001 …"
   ```
   A per-task file lock stops two agents from working on one task at once. After the run it reads Hermes's usage report and writes the model, tokens and cost into the note.
3. **Board access.** The agents use Hermes's `terminal` and `file` tools to run [`./board`](scripts/board.py) (`move`, `section`, `thread`, `set`, `show`). `board.py` enforces legal moves and who may make them, takes a lock, updates the note's frontmatter, appends the signed thread entry, re-renders `Board.md` + `Dashboard.md`, and makes the git commit.
4. **Questions.** With Telegram configured, the dispatcher sends the Builder's questions with `hermes -p builder send --to telegram`. You reply in Telegram, the Builder's Hermes **gateway** receives the reply, writes it into `## Questions & Answers` and ticks `- [x] answered`, and the dispatcher moves the task on. Without Telegram you get a macOS notification and answer in the note.

## Prerequisites
All free:
- macOS (or Linux), `git`, a GitHub account and the [`gh` CLI](https://cli.github.com/) (`brew install gh`, then `gh auth login`).
- [uv](https://docs.astral.sh/uv/) for Python 3.12 (`pip3 install --user uv` works if Homebrew is slow).
- [Obsidian](https://obsidian.md/) with the community plugins **Kanban** and **Dataview**.
- [Ollama](https://ollama.com/) for the local fallback model: `ollama pull qwen3:8b`.
- A free LLM key: **OpenRouter** (https://openrouter.ai/keys, use only `:free` models) and/or **Google AI Studio** (https://aistudio.google.com/apikey, free tier, with no billing account linked).
- Optional: a Telegram bot (@BotFather → `/newbot`) and your numeric user id (@userinfobot).

## Setup
```bash
# 1. Hermes Agent, pinned to v1.0.0 (official installer)
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/v1.0.0/scripts/install.sh -o hermes-install.sh
less hermes-install.sh                     # read it first
bash hermes-install.sh --branch v1.0.0 --non-interactive --skip-browser --skip-computer-use --no-gateway-service
# if the clone fails with HTTP 400, raise git's buffer for this one command:
#   GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=524288000 bash hermes-install.sh …
exec zsh && hermes --version               # → Hermes Agent v1.0.0

# 2. This repo
git clone https://github.com/engineergoraya/agent-project-board && cd agent-project-board
make setup                                 # .venv with Python 3.12 + requirements
cp .env.example .env                       # add OPENROUTER_API_KEY and/or GEMINI_API_KEY (+ Telegram)

# 3. The two Hermes agents
make agents                                # creates/refreshes Hermes profiles builder + reviewer
make doctor                                # checks every model in both fallback chains

# 4. Obsidian
#    Open folder as vault → agent-project-board/vault
#    Settings → Community plugins → turn on → Browse → install + enable "Kanban" and "Dataview"
#    Open Board.md (Kanban view) and Dashboard.md

# 5. (optional) Telegram for the Questions stage
#    Put TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USERS, TELEGRAM_HOME_CHANNEL in .env, then:
hermes -p builder gateway run              # keep running in its own terminal
```

## Run it: `make demo`
```bash
make watch        # terminal 1: live board (lanes, thread, git log, $0.00 meter)
make demo         # terminal 2: resets the board, creates TASK-001 from specs/board-stats.md,
                  #             runs the agents until the task reaches 👤 Human Review
```
When the card reaches ❓ Questions, answer on Telegram (or in the note: fill in `**A1.**` … and tick `- [x] answered`). When it reaches 👤 Human Review, open the PR link in the note, merge it if you agree, and drag the card to ✅ Done in Obsidian (the next `make dispatch` / `./board sync` records your drag).

Other commands (`make help`):

| Command | What it does |
|---|---|
| `make dispatch` | run the dispatcher forever (agents react as cards move) |
| `make once` | run exactly one agent step |
| `make new SPEC=specs/x.md TITLE="…"` | create a task from any spec file |
| `make board` / `make check` | list tasks / verify Board.md matches the notes |
| `make reset` / `make reset-target` | empty the board / close demo PRs in the target repo |
| `make test` / `make lint` | unit tests (board rules + dispatcher with a fake Hermes) / ruff |
| `git log --oneline -- vault` | the audit trail of every handoff |

## Repository layout
```
agent-project-board/
├── vault/                     # ← open this in Obsidian. THE BOARD.
│   ├── Board.md               # Kanban lanes (rendered by board.py)
│   ├── Dashboard.md           # per stage / per agent / cycle time / $0.00
│   ├── tasks/TASK-001.md      # one note per task
│   ├── agents/                # builder.md, reviewer.md, human.md (+ avatars)
│   └── README.md              # how the vault is organised
├── agents/
│   ├── builder/               # SOUL.md · config.yaml · skills/board-builder/SKILL.md
│   └── reviewer/              # SOUL.md · config.yaml · skills/board-reviewer/SKILL.md
├── orchestrator/
│   ├── dispatch.py            # board → Hermes agent runs
│   └── watch.py               # live terminal monitor (rich)
├── scripts/
│   ├── board.py               # the only way the board changes (lock, rules, git commit)
│   ├── install_agents.py      # agents/ → Hermes profiles
│   ├── notify.py              # questions → Telegram (hermes send) or macOS notification
│   ├── make_avatars.py        # ASCII grids → pixel-art SVG avatars
│   └── reset_target.py
├── specs/board-stats.md       # the spec for TASK-001
├── tests/                     # board rules + dispatcher (fake Hermes, no LLM)
├── docs/                      # ARCHITECTURE · PRESENTATION_OUTLINE · SCREENSHOT_CHECKLIST · presentation PDF + screenshots
├── .github/workflows/         # publish-vault.yml (Quartz → GitHub Pages)
├── Makefile  .env.example  .gitignore  requirements.txt
```

## Cost: $0

| Item | Tool | Cost |
|---|---|---|
| Board | Obsidian + Kanban + Dataview plugins | $0 |
| Agent harness | Hermes Agent v1.0.0 (MIT) | $0 |
| LLMs | OpenRouter `:free` models · Gemini API free tier · Ollama `qwen3:8b` locally | $0 |
| Code hosting, PRs, CI | GitHub (public repos) + GitHub Actions | $0 |
| Hosted vault | Quartz v4 + GitHub Pages | $0 |
| Questions channel | Telegram bot + Hermes gateway | $0 |
| Python tooling | uv, PyYAML, rich, pytest, ruff | $0 |
| **Total** | | **$0.00** |

Every agent run's token usage and model are logged in the task note (`model_used`, `tokens_used`, thread entries), and `cost_usd` stays `0`. The installer refuses OpenRouter models without the `:free` suffix.

> **Note:** Claude Code was used as a development tool to help write this repository. The runtime system (board, dispatcher, Hermes agents, models) uses only the free tools above and costs $0.

## Troubleshooting

| Problem | Fix |
|---|---|
| `429` / rate limit | Expected on free tiers. Hermes switches to the next model in `fallback_providers` (Gemini → Flash-Lite → Ollama) and the note shows which model ran. OpenRouter free models allow only a small number of requests per day without credits; `make doctor` shows which chain entries are ready. |
| Gemini `404 … no longer available to new users` | Older model ids are closed to new keys. Use a current id (`gemini-3.5-flash`, `gemini-3.1-flash-lite`) in `agents/*/config.yaml`, then `make agents`. |
| Everything is rate-limited | Make sure Ollama is running (`ollama serve`) and `qwen3:8b` is pulled. It's slower, but it's local and unlimited. |
| A task doesn't move | Read the transcript in `orchestrator/runs/TASK-…log`. After 2 runs without progress the dispatcher stops and writes `⚠️ … a human needs to look` in the thread. Fix the cause, then run `make dispatch` again. |
| `board.py: … may not move a task out of …` | Working as intended: each agent may only move tasks out of its own lanes. |
| Board looks wrong in Obsidian | `make check`, then `make render` (Board.md is always rebuilt from the notes). |
| `Gateway starting: deadline` (every agent run times out) | Hermes runs agents in a background gateway, and macOS blocks background apps from `~/Desktop`, `~/Documents` and `~/Downloads`. Keep the project in e.g. `~/Developer/`, then run `make agents` again. |
| A free model gives a shallow review | Free tiers vary in strength. When OpenRouter's daily quota is used up, the Reviewer falls back to Gemini Flash-Lite. Run the final demo early in the day (fresh quota). |
| `hermes: command not found` | `exec zsh` (the installer adds `~/.local/bin` to PATH). |
| Homebrew builds Rust from source when installing `uv` | Use `pip3 install --user uv` instead. |
| Telegram silent | `hermes -p builder gateway run` must be running; `TELEGRAM_ALLOWED_USERS` must contain your numeric id. |

## Tools used
Obsidian (+ Kanban, Dataview) · Hermes Agent v1.0.0 (profiles, skills, toolsets, fallback providers, `--usage-file`, `hermes send`, Telegram gateway) · OpenRouter free models · Google Gemini API free tier · Ollama · GitHub + `gh` + Actions + Pages · Quartz v4 · Python 3.12 (uv, PyYAML, rich, pytest, ruff) · Telegram.
