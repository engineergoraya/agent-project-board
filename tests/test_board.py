"""Tests for scripts/board.py. Each test gets its own empty temporary vault."""
import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


@pytest.fixture
def board(tmp_path, monkeypatch):
    monkeypatch.setenv("BOARD_VAULT", str(tmp_path / "vault"))
    monkeypatch.setenv("BOARD_GIT", "0")          # no git commits during tests
    import board as module
    return importlib.reload(module)               # re-read BOARD_VAULT


def make(board):
    return board.new_task("Add board-stats", "Print tasks per stage.", "high")


def test_new_task_lands_in_spec_and_on_board(board):
    task_id = make(board)
    assert task_id == "TASK-001"
    meta, body = board.read_task(task_id)
    assert meta["status"] == "spec" and meta["assignee"] == "builder" and meta["cost_usd"] == 0
    for name in board.SECTIONS:
        assert f"## {name}" in body
    assert board.read_board_lanes() == {"TASK-001": "spec"}
    assert make(board) == "TASK-002"


def test_happy_path_keeps_board_and_note_in_sync(board):
    task_id = make(board)
    for stage, who in [("planning", "builder"), ("building", "builder"),
                       ("review", "builder"), ("human_review", "reviewer"), ("done", "human")]:
        board.move(task_id, stage, by=who)
        meta, _ = board.read_task(task_id)
        assert meta["status"] == stage
        assert board.read_board_lanes()[task_id] == stage
    meta, body = board.read_task(task_id)
    assert meta["iteration"] == 1
    assert len(meta["history"]) == 6
    assert "🦉 **reviewer**" in body                      # signed thread entry
    assert board.cycle_minutes(meta) is not None


def test_illegal_move_is_refused(board):
    task_id = make(board)
    with pytest.raises(board.BoardError):
        board.move(task_id, "done", by="builder")
    board.move(task_id, "done", by="human", force=True)   # humans may force
    assert board.read_task(task_id)[0]["status"] == "done"


def test_review_loop_escalates_after_max_iterations(board):
    task_id = make(board)
    board.move(task_id, "planning", by="builder")
    board.move(task_id, "building", by="builder")              # iteration 1
    board.move(task_id, "review", by="builder")
    board.move(task_id, "building", by="reviewer")             # iteration 2
    board.move(task_id, "review", by="builder")
    landed = board.move(task_id, "building", by="reviewer")    # would be 3 → escalate
    meta, body = board.read_task(task_id)
    assert landed == "human_review" and meta["status"] == "human_review"
    assert meta["escalated"] is True and meta["iteration"] == 2
    assert "Escalated" in body


def test_sections_replace_append_and_heading_safety(board):
    task_id = make(board)
    _, body = board.read_task(task_id)
    body = board.set_section(body, "Plan", "## Steps\n1. do it")
    assert "### Steps" in body and "## Questions & Answers" in body
    body = board.set_section(body, "Build Log", "- first", append=True)   # replaces placeholder
    body = board.set_section(body, "Build Log", "- second", append=True)
    log = body.split("## Build Log")[1].split("## Review")[0]
    assert "- first\n- second" in log and "_(" not in log


def test_human_drag_in_obsidian_is_synced(board):
    task_id = make(board)
    text = board.BOARD.read_text()
    card = next(line for line in text.splitlines() if task_id in line)
    text = text.replace(card + "\n", "")                                     # lift card…
    text = text.replace("## 👤 Human Review\n\n", f"## 👤 Human Review\n\n{card}\n")  # …drop it
    board.BOARD.write_text(text)
    assert board.sync() == [f"{task_id}: spec → human_review (human drag)"]
    meta, body = board.read_task(task_id)
    assert meta["status"] == "human_review" and "dragging the card" in body


def test_cli_and_dashboard(board, capsys):
    assert board.main(["new", "--title", "T", "--spec", "S"]) == 0
    assert board.main(["set", "TASK-001", "tokens_used", "1234"]) == 0
    assert board.main(["move", "TASK-001", "done", "--by", "builder"]) == 2   # refused
    assert board.main(["check"]) == 0
    dash = board.DASHBOARD.read_text()
    assert "$0.00" in dash and "1,234 tokens" in dash


def test_agents_cannot_approve_their_own_work(board):
    task_id = make(board)
    with pytest.raises(board.BoardError):
        board.move(task_id, "planning", by="reviewer")         # not the reviewer's lane
    with pytest.raises(board.BoardError):
        board.move(task_id, "done", by="builder", force=True)  # force is human-only
    board.move(task_id, "human_review", by="human", force=True)
    with pytest.raises(board.BoardError):
        board.move(task_id, "done", by="reviewer")             # only a human approves
    board.move(task_id, "done", by="human")
