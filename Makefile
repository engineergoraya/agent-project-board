# Agent Project Board — common commands. Run `make help`.
PY := .venv/bin/python
UV ?= $(shell command -v uv || echo $(HOME)/Library/Python/3.9/bin/uv)
HERMES ?= $(shell command -v hermes || echo $(HOME)/.local/bin/hermes)
SPEC ?= specs/board-stats.md
TITLE ?= Add board-stats CLI command

.PHONY: help setup agents doctor test lint board check render avatars dispatch once watch \
        demo new reset reset-target

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  make %-13s %s\n", $$1, $$2}'

# ── setup ────────────────────────────────────────────────────────────────────
setup: ## create .venv (Python 3.12 via uv) and install requirements
	$(UV) venv --python 3.12 .venv
	$(UV) pip install --python $(PY) -r requirements.txt

agents: ## install/refresh the Hermes profiles `builder` and `reviewer` from agents/
	$(PY) scripts/install_agents.py

doctor: ## check Hermes, both agents' free-model fallback chains, gh and ollama
	$(HERMES) --version
	$(HERMES) -p builder fallback check
	$(HERMES) -p reviewer fallback check
	gh auth status
	ollama list

# ── quality ──────────────────────────────────────────────────────────────────
test: ## run the unit tests
	$(PY) -m pytest -q tests

lint: ## lint with ruff
	.venv/bin/ruff check .

# ── board ────────────────────────────────────────────────────────────────────
board: ## list tasks and their stage
	$(PY) scripts/board.py list

check: ## verify Board.md lanes match note statuses
	$(PY) scripts/board.py check

render: ## re-render Board.md and Dashboard.md from the task notes
	$(PY) scripts/board.py render

avatars: ## redraw the pixel-art avatars
	$(PY) scripts/make_avatars.py

new: ## create a task from SPEC (default specs/board-stats.md)
	$(PY) scripts/board.py new --title "$(TITLE)" --spec-file $(SPEC) --priority high

# ── agents at work ───────────────────────────────────────────────────────────
dispatch: ## run the dispatcher forever (wakes Builder/Reviewer as cards move)
	$(PY) orchestrator/dispatch.py

once: ## run the dispatcher for one step
	$(PY) orchestrator/dispatch.py --once

watch: ## live terminal monitor of the board (run in a second terminal)
	$(PY) orchestrator/watch.py

demo: reset new ## fresh task from the spec, then run it end to end until Human Review
	@echo "Tip: run 'make watch' in a second terminal, and open vault/Board.md in Obsidian."
	$(PY) orchestrator/dispatch.py --until-idle

reset: ## delete all tasks and re-render an empty board (commits the reset)
	rm -f vault/tasks/TASK-*.md
	rm -rf orchestrator/runs
	BOARD_GIT=0 $(PY) scripts/board.py render
	git add -A vault && git commit -q -m "Reset board" -- vault || true

reset-target: ## close demo PRs + delete their branches in the target repo
	$(PY) scripts/reset_target.py
