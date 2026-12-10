#!/usr/bin/env python3
"""dispatch.py — watches the Obsidian board and wakes up the right Hermes agent.

The loop (every few seconds):
  1. `board.sync()`  → if a human dragged a card in Obsidian, record it.
  2. For each task, look at its stage (frontmatter `status`):
        📝 Spec / 🧭 Planning  → run Hermes profile `builder`  with skill board-builder (PLAN)
        🔨 Building            → run Hermes profile `builder`  with skill board-builder (BUILD)
        🔍 Review              → run Hermes profile `reviewer` with skill board-reviewer
        ❓ Questions           → ask the human (Telegram if configured), wait for the answer
        👤 Human Review / Done → nothing, a human owns it
  3. After each agent run, read Hermes's usage report and write the model, tokens and
     cost into the task note.

The dispatcher never does the agents' work. It only decides WHO runs and WHEN.
A per-task file lock makes sure two agents never work on the same task at once.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import board  # noqa: E402  (our board helper: scripts/board.py)
import notify  # noqa: E402  (Telegram via Hermes: scripts/notify.py)

RUNS = ROOT / "orchestrator" / "runs"          # full transcripts of every agent run (gitignored)
LOCKS = ROOT / "orchestrator" / "runs" / "locks"
HERMES = shutil.which("hermes") or str(Path.home() / ".local" / "bin" / "hermes")
MAX_ATTEMPTS = 2                                # agent runs per stage before we give up
RUN_TIMEOUT = 30 * 60                           # seconds

# stage → (Hermes profile, skill, step name in the skill)
JOBS = {
    "spec":     ("builder", "board-builder", "PLAN"),
    "planning": ("builder", "board-builder", "PLAN"),
    "building": ("builder", "board-builder", "BUILD"),
    "review":   ("reviewer", "board-reviewer", "REVIEW"),
}

attempts: dict[str, int] = {}                   # "TASK-001:building:1" → runs so far


def log(msg: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def load_env() -> dict:
    """Our .env (API keys, TARGET_REPO) on top of the normal environment."""
    env = dict(os.environ)
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                if value.strip():
                    env[key.strip()] = value.strip()
    return env


def task_lock(task_id: str):
    """Non-blocking per-task lock. Returns an open file (keep it!) or None if busy."""
    LOCKS.mkdir(parents=True, exist_ok=True)
    fh = open(LOCKS / f"{task_id}.lock", "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except BlockingIOError:
        fh.close()
        return None


def build_prompt(meta: dict, step: str, skill: str) -> str:
    lane = board.STAGE[meta["status"]]["lane"]
    return (
        f"Use your `{skill}` skill. Task: {meta['id']} (\"{meta['title']}\"), "
        f"currently in {lane}, iteration {meta.get('iteration', 0)}.\n"
        f"Do the stage {step} procedure from the skill exactly, for {meta['id']} only. "
        f"Run all commands from the repo root {ROOT}. When the handoff `./board move` "
        f"has succeeded, stop and reply with one short sentence saying what you did."
    )


def record_usage(task_id: str, agent: str, step: str, usage_file: Path,
                 exit_code: int, seconds: float) -> None:
    """Copy model + tokens from Hermes's --usage-file report into the task note."""
    usage = {}
    if usage_file.exists():
        try:
            usage = json.loads(usage_file.read_text())
        except json.JSONDecodeError:
            pass
    total = usage.get("total_including_auxiliary") or {}
    tokens = int(total.get("total_tokens") or usage.get("total_tokens") or 0)
    model = usage.get("model") or "unknown"
    provider = usage.get("provider") or "?"
    with board.vault_lock():
        meta, body = board.read_task(task_id)
        models = [m for m in str(meta.get("model_used") or "").split(", ") if m]
        if f"{provider}/{model}" not in models:
            models.append(f"{provider}/{model}")
        meta["model_used"] = ", ".join(models)
        meta["tokens_used"] = int(meta.get("tokens_used") or 0) + tokens
        meta["cost_usd"] = 0
        status = "ok" if exit_code == 0 else f"exit {exit_code}"
        body = board.append_thread(
            body, "dispatcher",
            f"ran {board.AVATAR[agent]} {agent} ({step}) via Hermes · model `{provider}/{model}` "
            f"· {tokens:,} tokens · {usage.get('api_calls', '?')} calls · $0.00 · "
            f"{seconds / 60:.1f} min · {status}")
        board.write_task(meta, body)
        board.render_board()
        board.write_dashboard()
        board.git_commit(f"[{task_id}] usage: {agent} {step} {provider}/{model} {tokens} tokens")


def save_session_transcript(agent: str, usage_file: Path) -> None:
    """Export the full Hermes session (every message + tool call) as markdown next to the run."""
    try:
        session_id = json.loads(usage_file.read_text()).get("session_id")
    except (OSError, json.JSONDecodeError):
        return
    if session_id:
        subprocess.run([HERMES, "-p", agent, "sessions", "export", "--format", "md",
                        "--session-id", session_id, str(RUNS / "sessions")],
                       capture_output=True, check=False)


def run_agent(meta: dict, env: dict, attempt: int = 1) -> None:
    agent, skill, step = JOBS[meta["status"]]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    RUNS.mkdir(parents=True, exist_ok=True)
    name = f"{meta['id']}-{agent}-{step}-it{meta.get('iteration', 0)}-try{attempt}-{stamp}"
    usage_file = RUNS / f"{name}.usage.json"
    transcript = RUNS / f"{name}.log"
    # `hermes -z` = one-shot: run the agent until it is done, print its final answer, exit.
    cmd = [HERMES, "-p", agent, "--usage-file", str(usage_file),
           "-t", "file,terminal,skills", "--skills", skill,
           "-z", build_prompt(meta, step, skill)]
    log(f"▶ {meta['id']}: {board.AVATAR[agent]} {agent} {step}  (transcript: {transcript.name})")
    started = time.time()
    env = {**env, "BOARD_TASK": meta["id"]}
    with open(transcript, "w") as out:
        try:
            proc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=RUN_TIMEOUT, check=False)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = 124
    seconds = time.time() - started
    save_session_transcript(agent, usage_file)
    record_usage(meta["id"], agent, step, usage_file, code, seconds)
    after, _ = board.read_task(meta["id"])
    log(f"■ {meta['id']}: {agent} finished in {seconds / 60:.1f} min, exit {code}, "
        f"now in {board.STAGE[after['status']]['lane']}")


QUESTION_SENT = "📨 questions sent to the human"


def handle_questions(meta: dict, env: dict) -> None:
    """❓ Questions: ask the human once; continue when the note says `- [x] answered`."""
    _, body = board.read_task(meta["id"])
    qa = body.split("## Questions & Answers", 1)[1].split("\n## ", 1)[0]
    if re.search(r"^- \[x\] answered", qa, re.M | re.I):
        board.move(meta["id"], "building", by="dispatcher",
                   note="Human answered the questions — back to the Builder")
        log(f"✔ {meta['id']}: answers received → 🔨 Building")
        return
    if QUESTION_SENT in body:
        return                                          # already asked, keep waiting
    sent_via = notify.ask_human(meta["id"], meta["title"], qa.strip(), env)
    with board.vault_lock():
        meta2, body2 = board.read_task(meta["id"])
        body2 = board.append_thread(body2, "dispatcher", f"{QUESTION_SENT} via {sent_via}")
        board.write_task(meta2, body2)
        board.git_commit(f"[{meta['id']}] questions sent via {sent_via}")
    log(f"❓ {meta['id']}: questions sent via {sent_via}; waiting for the answer")


def tick(env: dict) -> bool:
    """One pass over the board. Returns True if any agent ran."""
    for message in board.sync():
        log(f"👤 {message}")
    ran = False
    for meta in board.all_tasks():
        status = meta["status"]
        if status == "questions":
            handle_questions(meta, env)
            continue
        if status not in JOBS:
            continue
        key = f"{meta['id']}:{status}:{meta.get('iteration', 0)}"
        if attempts.get(key, 0) >= MAX_ATTEMPTS:
            continue                                    # gave up; a human must step in
        lock = task_lock(meta["id"])
        if lock is None:
            continue                                    # another agent is on this task
        try:
            attempts[key] = attempts.get(key, 0) + 1
            run_agent(meta, env, attempts[key])
            ran = True
            after, _ = board.read_task(meta["id"])
            if after["status"] == status and attempts[key] >= MAX_ATTEMPTS:
                with board.vault_lock():                # give up loudly, in the thread
                    m, b = board.read_task(meta["id"])
                    b = board.append_thread(b, "dispatcher",
                                            f"⚠️ {JOBS[status][0]} made no progress after "
                                            f"{MAX_ATTEMPTS} runs — a human needs to look")
                    board.write_task(m, b)
                    board.git_commit(f"[{meta['id']}] stuck in {status}")
        finally:
            lock.close()
        break                       # re-read the board after every run (state has changed)
    return ran


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Hermes agents for tasks on the board.")
    parser.add_argument("--once", action="store_true", help="one pass, then exit")
    parser.add_argument("--until-idle", action="store_true",
                        help="keep going until no task needs an agent (for make demo)")
    parser.add_argument("--interval", type=float, default=5.0, help="seconds between passes")
    args = parser.parse_args()
    env = load_env()
    log(f"dispatcher watching {board.VAULT}  (hermes: {HERMES})")
    while True:
        ran = tick(env)
        if args.once or (args.until_idle and not ran and not waiting_on_agents()):
            return 0
        if not ran:
            time.sleep(args.interval)


def waiting_on_agents() -> bool:
    """True while some task sits in an agent lane we haven't given up on, or in ❓ Questions."""
    for meta in board.all_tasks():
        if meta["status"] == "questions":
            return True
        key = f"{meta['id']}:{meta['status']}:{meta.get('iteration', 0)}"
        if meta["status"] in JOBS and attempts.get(key, 0) < MAX_ATTEMPTS:
            return True
    return False


if __name__ == "__main__":
    sys.exit(main())
