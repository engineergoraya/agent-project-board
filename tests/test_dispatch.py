"""Dispatcher tests with a FAKE `hermes` (no LLM): checks routing, questions, usage, give-up."""
import importlib
import json
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "orchestrator")]

FAKE_HERMES = textwrap.dedent("""\
    #!{python}
    # Pretends to be `hermes -p <agent> chat --oneshot …`: does the move the real agent would.
    import json, os, sys
    sys.path.insert(0, {scripts!r})
    import board
    args = sys.argv[1:]
    agent = args[args.index("-p") + 1]
    usage = args[args.index("--usage-file") + 1]
    task = os.environ["BOARD_TASK"]
    status = board.read_task(task)[0]["status"]
    behaviour = os.environ.get("FAKE_BEHAVIOUR", "normal")
    if behaviour == "normal":
        if agent == "builder" and status in ("spec", "planning"):
            if status == "spec":
                board.move(task, "planning", by="builder")
            board.move(task, "questions", by="builder", note="1 question")
        elif agent == "builder" and status == "building":
            board.move(task, "review", by="builder", note="PR ready")
        elif agent == "reviewer":
            verdict = os.environ.get("FAKE_VERDICT", "approve")
            board.move(task, "human_review" if verdict == "approve" else "building", by="reviewer")
    json.dump({{"model": "fake-free-model", "provider": "fake", "api_calls": 3,
               "total_including_auxiliary": {{"total_tokens": 1000}}}}, open(usage, "w"))
    """)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("BOARD_VAULT", str(tmp_path / "vault"))
    monkeypatch.setenv("BOARD_GIT", "0")
    fake = tmp_path / "hermes"
    fake.write_text(FAKE_HERMES.format(python=sys.executable, scripts=str(ROOT / "scripts")))
    fake.chmod(0o755)
    import board
    importlib.reload(board)
    import dispatch
    importlib.reload(dispatch)
    monkeypatch.setattr(dispatch, "HERMES", str(fake))
    monkeypatch.setattr(dispatch, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(dispatch, "LOCKS", tmp_path / "runs" / "locks")
    monkeypatch.setattr(dispatch.notify, "ask_human", lambda *a: "test")
    dispatch.attempts.clear()
    return board, dispatch


def answer(board, task_id):
    _, body = board.read_task(task_id)
    body = board.set_section(body, "Questions & Answers", "**Q1.** x\n**A1.** table\n\n- [x] answered")
    board.write_task(board.read_task(task_id)[0], body)


def test_full_journey_with_fake_agents(env, monkeypatch):
    board, dispatch = env
    task_id = board.new_task("Add board-stats", "spec text")
    vars_ = dict(__import__("os").environ)

    assert dispatch.tick(vars_)                         # builder plans → asks a question
    assert board.read_task(task_id)[0]["status"] == "questions"
    assert not dispatch.tick(vars_)                     # waiting on the human: nobody runs
    assert dispatch.QUESTION_SENT in board.read_task(task_id)[1]

    answer(board, task_id)
    dispatch.tick(vars_)                                # dispatcher sees the tick → building
    assert board.read_task(task_id)[0]["status"] == "building"
    dispatch.tick(vars_)                                # builder builds → review
    dispatch.tick(vars_)                                # reviewer approves → human review
    meta, body = board.read_task(task_id)
    assert meta["status"] == "human_review"
    assert meta["tokens_used"] == 3000 and meta["model_used"] == "fake/fake-free-model"
    assert body.count("via Hermes") == 3 and "$0.00" in body
    assert not dispatch.waiting_on_agents()             # make demo would stop here


def test_changes_requested_loops_back_to_builder(env, monkeypatch):
    board, dispatch = env
    task_id = board.new_task("T", "S")
    board.move(task_id, "planning", by="builder")
    board.move(task_id, "building", by="builder")
    board.move(task_id, "review", by="builder")
    monkeypatch.setenv("FAKE_VERDICT", "changes")
    dispatch.tick(dict(__import__("os").environ))
    meta, _ = board.read_task(task_id)
    assert meta["status"] == "building" and meta["iteration"] == 2


def test_stuck_agent_gives_up_after_max_attempts(env, monkeypatch):
    board, dispatch = env
    task_id = board.new_task("T", "S")
    monkeypatch.setenv("FAKE_BEHAVIOUR", "do-nothing")
    environ = dict(__import__("os").environ)
    assert dispatch.tick(environ) and dispatch.tick(environ)
    assert not dispatch.tick(environ)                   # third pass: gave up, nobody runs
    assert "made no progress" in board.read_task(task_id)[1]
    usage_reports = list((dispatch.RUNS).glob("*.usage.json"))
    assert len(usage_reports) == 2 and json.loads(usage_reports[0].read_text())["provider"] == "fake"
