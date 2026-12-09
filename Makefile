# Agent Project Board — common commands. Run `make help`.
PY := .venv/bin/python
UV ?= $(shell command -v uv || echo $(HOME)/Library/Python/3.9/bin/uv)

.PHONY: help setup test board check avatars reset render

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## create .venv (Python 3.12 via uv) and install requirements
	$(UV) venv --python 3.12 .venv
	$(UV) pip install --python $(PY) -r requirements.txt

test: ## run the unit tests
	$(PY) -m pytest -q

board: ## list tasks and their stage
	$(PY) scripts/board.py list

check: ## verify Board.md lanes match note statuses
	$(PY) scripts/board.py check

avatars: ## redraw the pixel-art avatars
	$(PY) scripts/make_avatars.py

reset: ## delete all tasks and re-render an empty board (commits the reset)
	rm -f vault/tasks/TASK-*.md
	BOARD_GIT=0 $(PY) scripts/board.py render
	git add -A vault && git commit -q -m "Reset board" -- vault || true

render: ## re-render Board.md and Dashboard.md from the task notes
	$(PY) scripts/board.py render
