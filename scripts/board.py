#!/usr/bin/env python3
"""board.py — the ONE way agents, the dispatcher and humans change the board.

Big idea
--------
* Every task is a markdown note:  vault/tasks/TASK-001.md
  Its YAML frontmatter `status` field is the source of truth for "which stage is it in".
* vault/Board.md (Obsidian Kanban plugin format) is a VIEW that we re-render from the
  task notes after every change, so the board and the notes can never drift apart.
* If a human drags a card in Obsidian, `board.py sync` notices the card is in a
  different lane than the note says, and records that as a move made by the human.
* Every stage change: updates frontmatter, appends a signed entry to `## Agent Thread`,
  re-renders the board + dashboard, and makes a git commit like
      [TASK-001] Review → Human Review (reviewer)
  That git log is the audit trail that proves nobody copy-pasted anything.

Usage (agents call these through their Hermes terminal tool):
    board.py new --title "..." --spec "..."            create a task in 📝 Spec
    board.py move TASK-001 review --by builder --note "PR opened"
    board.py section TASK-001 Plan --text "..."         replace a section's text
    board.py section TASK-001 "Build Log" --append --text "..."
    board.py thread TASK-001 --by reviewer --msg "..."  add a chat-style entry
    board.py set TASK-001 pr_url https://...            set one frontmatter field
    board.py show TASK-001 | list | sync | render | dashboard | check
"""
from __future__ import annotations

import argparse
import fcntl
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import yaml

# ── Where things live ────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]                      # repo root
VAULT = Path(os.environ.get("BOARD_VAULT", ROOT / "vault")).resolve()
TASKS = VAULT / "tasks"
BOARD = VAULT / "Board.md"
DASHBOARD = VAULT / "Dashboard.md"
LOCK_FILE = VAULT / ".board.lock"          # gitignored
MAX_ITERATIONS = 2                         # build rounds before we escalate to a human

# ── The stages (lanes), in board order ───────────────────────────────────────
# key:   short name used in frontmatter `status` and on the command line
# lane:  heading shown on the Obsidian Kanban board
# owner: who is expected to act next (becomes frontmatter `assignee`)
STAGES = [
    {"key": "spec",         "lane": "📝 Spec",              "owner": "builder"},
    {"key": "planning",     "lane": "🧭 Planning (Agent)",  "owner": "builder"},
    {"key": "questions",    "lane": "❓ Questions",          "owner": "human"},
    {"key": "building",     "lane": "🔨 Building (Agent)",  "owner": "builder"},
    {"key": "review",       "lane": "🔍 Review (Agent)",    "owner": "reviewer"},
    {"key": "human_review", "lane": "👤 Human Review",      "owner": "human"},
    {"key": "done",         "lane": "✅ Done",              "owner": "human"},
]
STAGE = {s["key"]: s for s in STAGES}
ORDER = [s["key"] for s in STAGES]

# Which moves are legal. Anything else is refused (unless --force, used for humans).
TRANSITIONS = {
    "spec":         {"planning"},
    "planning":     {"questions", "building"},
    "questions":    {"planning", "building"},
    "building":     {"review", "questions"},
    "review":       {"building", "human_review"},
    "human_review": {"done", "building"},
    "done":         set(),
}

# Who may move a task OUT of each stage. Agents can't approve their own work:
# only a human can take a task out of Human Review. `--force` is reserved for humans.
MOVERS = {
    "spec":         {"builder", "human"},
    "planning":     {"builder", "human"},
    "questions":    {"builder", "dispatcher", "human"},   # an answer arrived (Telegram or note)
    "building":     {"builder", "human"},
    "review":       {"reviewer", "human"},
    "human_review": {"human"},
    "done":         {"human"},
}

AVATAR = {"builder": "🔨", "reviewer": "🦉", "human": "👤", "dispatcher": "⚙️"}

SECTIONS = ["Spec", "Plan", "Questions & Answers", "Build Log", "Review", "Agent Thread"]


class BoardError(Exception):
    """A friendly error we print without a traceback."""


# ── Small helpers ────────────────────────────────────────────────────────────
def now() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def short_time(iso: str) -> str:
    return iso.replace("T", " ")[:16]


@contextmanager
def vault_lock():
    """Only one process may change the vault at a time (an OS-level file lock).

    The dispatcher, the Builder and the Reviewer all go through this, so two agents
    can never write the same note or Board.md at the same moment.
    """
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)          # waits until the lock is free
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def task_path(task_id: str) -> Path:
    task_id = task_id.upper()
    if not re.fullmatch(r"TASK-\d{3,}", task_id):
        raise BoardError(f"bad task id {task_id!r} (expected e.g. TASK-001)")
    path = TASKS / f"{task_id}.md"
    if not path.exists():
        raise BoardError(f"{task_id} not found at {path}")
    return path


# ── Reading / writing a task note (frontmatter + body) ──────────────────────
def read_task(task_id: str) -> tuple[dict, str]:
    text = task_path(task_id).read_text()
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        raise BoardError(f"{task_id} has no YAML frontmatter")
    return yaml.safe_load(match.group(1)) or {}, match.group(2)


def write_task(meta: dict, body: str) -> None:
    front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    (TASKS / f"{meta['id']}.md").write_text(f"---\n{front}\n---\n{body}")


def all_tasks() -> list[dict]:
    tasks = []
    for path in sorted(TASKS.glob("TASK-*.md")):
        meta, _ = read_task(path.stem)
        tasks.append(meta)
    return tasks


def set_section(body: str, name: str, text: str, append: bool = False) -> str:
    """Replace (or append to) the text under `## name`, up to the next `## ` heading."""
    pattern = re.compile(rf"(^## {re.escape(name)}[ \t]*\n)(.*?)(?=^## |\Z)", re.S | re.M)
    match = pattern.search(body)
    if not match:
        raise BoardError(f"section '## {name}' not found (sections: {', '.join(SECTIONS)})")
    # An agent's text must not contain its own "## " headings, or it would split our sections.
    text = re.sub(r"^#{1,2} ", "### ", text, flags=re.M)
    old = match.group(2).strip()
    placeholder = old.startswith("_(") and old.endswith(")_")      # e.g. _(Builder writes…)_
    if append and old and not placeholder:
        new = f"{old}\n{text.strip()}"
    else:
        new = text.strip()
    return body[: match.start(2)] + new + "\n\n" + body[match.end(2):]


def thread_entry(who: str, msg: str, when: str | None = None) -> str:
    """One chat-style line in ## Agent Thread, signed by the agent."""
    return f"- **{short_time(when or now())}** · {AVATAR.get(who, '•')} **{who}** — {msg}"


def append_thread(body: str, who: str, msg: str, when: str | None = None) -> str:
    return set_section(body, "Agent Thread", thread_entry(who, msg, when), append=True)


# ── Git audit trail ─────────────────────────────────────────────────────────
def git_commit(message: str) -> None:
    """Commit only the vault folder. Skipped when BOARD_GIT=0 (tests) or no repo."""
    if os.environ.get("BOARD_GIT", "1") == "0":
        return
    inside = subprocess.run(["git", "-C", str(VAULT), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True, check=False)
    if inside.returncode != 0:
        return
    top = inside.stdout.strip()
    subprocess.run(["git", "-C", top, "add", "-A", "--", str(VAULT)], check=True)
    staged = subprocess.run(["git", "-C", top, "diff", "--cached", "--quiet", "--", str(VAULT)], check=False)
    if staged.returncode != 0:                               # something to commit
        subprocess.run(["git", "-C", top, "commit", "-q", "-m", message, "--", str(VAULT)],
                       check=True)


# ── Rendering the Kanban board (Obsidian Kanban plugin markdown) ────────────
def card_text(meta: dict) -> str:
    owner = meta.get("assignee", "")
    bits = [f"[[{meta['id']}]] {meta['title']}", f"{AVATAR.get(owner, '')} {owner}".strip()]
    if meta.get("iteration"):
        bits.append(f"iter {meta['iteration']}")
    if meta.get("escalated"):
        bits.append("⚠️ escalated")
    if meta.get("pr_url"):
        bits.append(f"[PR]({meta['pr_url']})")
    return " · ".join(bits)


def render_board() -> None:
    tasks = all_tasks()
    lines = ["---", "", "kanban-plugin: board", "", "---", ""]
    for stage in STAGES:
        lines.append(f"## {stage['lane']}")
        lines.append("")
        if stage["key"] == "done":
            lines.append("**Complete**")            # Kanban plugin: marks the lane as "done"
        box = "x" if stage["key"] == "done" else " "
        for meta in tasks:
            if meta.get("status") == stage["key"]:
                lines.append(f"- [{box}] {card_text(meta)}")
        lines += ["", ""]
    lines += ["", "%% kanban:settings", "```", '{"kanban-plugin":"board","list-collapse":'
              + "[" + ",".join(["false"] * len(STAGES)) + "]}", "```", "%%", ""]
    BOARD.write_text("\n".join(lines))


def lane_to_stage(heading: str) -> str | None:
    heading = heading.strip().lower()
    for stage in STAGES:
        if heading == stage["lane"].lower():
            return stage["key"]
    for stage in STAGES:                      # tolerate small edits to the heading text
        word = stage["lane"].split(" ", 1)[1].split(" (")[0].lower()
        if word in heading:
            return stage["key"]
    return None


def read_board_lanes() -> dict[str, str]:
    """Which lane is each card in on Board.md right now? → {"TASK-001": "review", ...}"""
    if not BOARD.exists():
        return {}
    where, current = {}, None
    for line in BOARD.read_text().splitlines():
        if line.startswith("## "):
            current = lane_to_stage(line[3:])
        elif current and line.lstrip().startswith("- ["):
            for task_id in re.findall(r"\[\[(TASK-\d+)", line):
                where[task_id] = current
    return where


def lane_name(key: str) -> str:
    """'🔍 Review (Agent)' → 'Review' (used in git commit messages)."""
    return STAGE[key]["lane"].split(" ", 1)[1].replace(" (Agent)", "")


# ── The core operation: move a task to another stage ───────────────────────
def move(task_id: str, to: str, by: str, note: str = "", force: bool = False) -> str:
    """Move a task; returns the stage it actually landed in (may be escalated)."""
    if to not in STAGE:
        raise BoardError(f"unknown stage {to!r}; choose from {', '.join(ORDER)}")
    with vault_lock():
        meta, body = read_task(task_id)
        frm = meta["status"]
        if to == frm:
            raise BoardError(f"{meta['id']} is already in {STAGE[to]['lane']}")
        if by not in MOVERS[frm]:
            raise BoardError(f"{meta['id']}: {by} may not move a task out of {STAGE[frm]['lane']} "
                             f"(allowed: {', '.join(sorted(MOVERS[frm]))})")
        if force and by != "human":
            raise BoardError("--force is only for humans")
        if not force and to not in TRANSITIONS[frm]:
            allowed = ", ".join(sorted(TRANSITIONS[frm])) or "nothing (final stage)"
            raise BoardError(f"{meta['id']}: {frm} → {to} is not allowed (allowed: {allowed})")

        # Iteration counting: each build round is one iteration.
        if to == "building":
            if frm in ("review", "human_review"):
                meta["iteration"] = int(meta.get("iteration", 0)) + 1
            else:
                meta["iteration"] = max(1, int(meta.get("iteration", 0)))
            if frm == "review" and meta["iteration"] > MAX_ITERATIONS:
                # Too many review rounds: stop the loop and hand it to a human.
                meta["iteration"] = MAX_ITERATIONS
                meta["escalated"] = True
                to = "human_review"
                note = (note + " " if note else "") + (
                    f"⚠️ Escalated: still failing review after {MAX_ITERATIONS} iterations.")

        stamp = now()
        meta["status"] = to
        meta["assignee"] = STAGE[to]["owner"]
        meta["updated"] = stamp
        meta.setdefault("history", []).append(f"{stamp} | {frm} → {to} | {by}")
        arrow = f"`{STAGE[frm]['lane']}` → `{STAGE[to]['lane']}`"
        body = append_thread(body, by, f"{arrow}" + (f" — {note}" if note else ""), stamp)
        write_task(meta, body)
        render_board()
        write_dashboard()
        git_commit(f"[{meta['id']}] {lane_name(frm)} → {lane_name(to)} ({by})")
        return to


def sync() -> list[str]:
    """Apply moves a human made by dragging cards in Obsidian. Returns messages."""
    messages = []
    on_board = read_board_lanes()
    for meta in all_tasks():
        lane = on_board.get(meta["id"])
        if lane and lane != meta["status"]:
            landed = move(meta["id"], lane, by="human", force=True,
                          note="moved by dragging the card in Obsidian")
            messages.append(f"{meta['id']}: {meta['status']} → {landed} (human drag)")
    with vault_lock():
        render_board()
    return messages


# ── Creating a task ─────────────────────────────────────────────────────────
def next_id() -> str:
    numbers = [int(p.stem.split("-")[1]) for p in TASKS.glob("TASK-*.md")]
    return f"TASK-{(max(numbers) + 1) if numbers else 1:03d}"


def new_task(title: str, spec: str, priority: str = "medium", by: str = "human") -> str:
    with vault_lock():
        TASKS.mkdir(parents=True, exist_ok=True)
        task_id, stamp = next_id(), now()
        meta = {
            "id": task_id, "title": title, "status": "spec", "assignee": "builder",
            "priority": priority, "created": stamp, "updated": stamp, "iteration": 0,
            "pr_url": "", "model_used": "", "tokens_used": 0, "cost_usd": 0,
            "escalated": False, "history": [f"{stamp} | new → spec | {by}"], "tags": ["task"],
        }
        placeholders = {
            "Plan": "_(🔨 builder writes the plan here)_",
            "Questions & Answers": "_(open questions and the human's answers)_",
            "Build Log": "_(🔨 builder logs branch, commits and the PR here)_",
            "Review": "_(🦉 reviewer writes the verdict here)_",
        }
        parts = [f"\n# {task_id} · {title}\n"]
        for name in SECTIONS:
            if name == "Spec":
                text = spec.strip()
            elif name == "Agent Thread":
                text = thread_entry(by, "Created task in `📝 Spec`", stamp)
            else:
                text = placeholders[name]
            parts.append(f"## {name}\n{text}\n")
        write_task(meta, "\n".join(parts))
        render_board()
        write_dashboard()
        git_commit(f"[{task_id}] New task: {title} ({by})")
        return task_id


# ── Dashboard (plain markdown, so it also renders on the Quartz website) ────
def parse_history(meta: dict) -> list[tuple[datetime, str, str, str]]:
    rows = []
    for line in meta.get("history", []):
        stamp, change, who = [part.strip() for part in line.split("|")]
        frm, to = [part.strip() for part in change.split("→")]
        rows.append((datetime.fromisoformat(stamp), frm, to, who))
    return rows


def stage_durations(meta: dict) -> dict[str, float]:
    """Minutes spent in each stage (time between entering it and leaving it)."""
    rows = parse_history(meta)
    spent: dict[str, float] = {}
    for (start, _, stage, _), (end, _, _, _) in zip(rows, rows[1:], strict=False):
        spent[stage] = spent.get(stage, 0) + (end - start).total_seconds() / 60
    if rows and rows[-1][2] != "done":           # still sitting in its current stage
        last_time, _, stage, _ = rows[-1]
        spent[stage] = spent.get(stage, 0) + (datetime.now() - last_time).total_seconds() / 60
    return spent


def cycle_minutes(meta: dict) -> float | None:
    """Assignment → first arrival in Human Review (the brief's definition of the journey)."""
    rows = parse_history(meta)
    for when, _, to, _ in rows:
        if to == "human_review":
            return (when - rows[0][0]).total_seconds() / 60
    return None


def fmt_minutes(minutes: float | None) -> str:
    if minutes is None:
        return "—"
    return f"{minutes:.1f} min" if minutes < 120 else f"{minutes / 60:.1f} h"


def write_dashboard() -> None:
    tasks = all_tasks()
    out = ["---", "tags: [dashboard]", "---", "",
           "# 📊 Agent Board Dashboard", "",
           f"_Regenerated by `scripts/board.py` on every move · last update {short_time(now())}_", "",
           "> [!success] 💰 Total spent: **$0.00**",
           f"> {len(tasks)} task(s) · {sum(int(t.get('tokens_used') or 0) for t in tasks):,} tokens "
           "· free models only (OpenRouter `:free` → Gemini free tier → local Ollama)", "",
           "## Tasks per stage", "", "| Stage | Tasks |", "|---|---|"]
    for stage in STAGES:
        out.append(f"| {stage['lane']} | {sum(t['status'] == stage['key'] for t in tasks)} |")

    out += ["", "## Per agent", "", "| Agent | Assigned now | Handoffs made |", "|---|---|---|"]
    for who in ["builder", "reviewer", "human"]:
        assigned = sum(t.get("assignee") == who for t in tasks)
        handoffs = sum(1 for t in tasks for row in parse_history(t) if row[3] == who)
        out.append(f"| {AVATAR[who]} {who} | {assigned} | {handoffs} |")

    cycles = [c for c in (cycle_minutes(t) for t in tasks) if c is not None]
    avg = sum(cycles) / len(cycles) if cycles else None
    out += ["", "## Cycle time", "",
            f"**Average assignment → Human Review:** {fmt_minutes(avg)} "
            f"({len(cycles)} task(s) reached human review)", "",
            "| Task | Iterations | " + " | ".join(s["lane"] for s in STAGES[:-1])
            + " | Total | Model | Tokens | Cost |",
            "|---" * (len(STAGES) + 5) + "|"]
    for t in tasks:
        spent = stage_durations(t)
        cells = [fmt_minutes(spent.get(s["key"])) for s in STAGES[:-1]]
        out.append(f"| [[{t['id']}]] | {t.get('iteration', 0)} | " + " | ".join(cells)
                   + f" | {fmt_minutes(cycle_minutes(t))} | {t.get('model_used') or '—'} "
                   f"| {int(t.get('tokens_used') or 0):,} | $0.00 |")

    out += ["", "## Live view (Obsidian Dataview plugin)", "",
            "```dataview",
            "TABLE status, assignee, iteration, model_used, tokens_used, updated",
            'FROM "tasks"', "SORT id ASC", "```", ""]
    DASHBOARD.write_text("\n".join(out))


# ── Command line ────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Change the Obsidian agent board safely.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="create a task in 📝 Spec")
    p.add_argument("--title", required=True)
    p.add_argument("--spec", help="spec text (or use --spec-file)")
    p.add_argument("--spec-file")
    p.add_argument("--priority", default="medium", choices=["low", "medium", "high"])
    p.add_argument("--by", default="human")

    p = sub.add_parser("move", help="move a task to another stage")
    p.add_argument("task")
    p.add_argument("to", choices=ORDER)
    p.add_argument("--by", required=True, choices=["builder", "reviewer", "human", "dispatcher"])
    p.add_argument("--note", default="")
    p.add_argument("--force", action="store_true", help="skip the transition rules (humans)")

    p = sub.add_parser("section", help="write text into a section of the task note")
    p.add_argument("task")
    p.add_argument("name", choices=SECTIONS[:-1])
    p.add_argument("--text", help="text (or use --file)")
    p.add_argument("--file")
    p.add_argument("--append", action="store_true")

    p = sub.add_parser("thread", help="add a signed message to ## Agent Thread")
    p.add_argument("task")
    p.add_argument("--by", required=True)
    p.add_argument("--msg", required=True)

    p = sub.add_parser("set", help="set one frontmatter field")
    p.add_argument("task")
    p.add_argument("field", choices=["pr_url", "model_used", "tokens_used", "priority", "title"])
    p.add_argument("value")

    p = sub.add_parser("show", help="print a task note")
    p.add_argument("task")
    sub.add_parser("list", help="list tasks and their stage")
    sub.add_parser("sync", help="apply card drags made in Obsidian")
    sub.add_parser("render", help="re-render Board.md and Dashboard.md")
    sub.add_parser("check", help="verify board lanes match note statuses")

    args = parser.parse_args(argv)
    try:
        return run(args)
    except BoardError as err:
        print(f"board.py: {err}", file=sys.stderr)
        return 2


def read_text_arg(text: str | None, file: str | None) -> str:
    if file:
        return Path(file).read_text()
    if text is None:
        raise BoardError("give --text or --file")
    return text


def run(args) -> int:
    if args.cmd == "new":
        spec = read_text_arg(args.spec, args.spec_file)
        print(new_task(args.title, spec, args.priority, args.by))
    elif args.cmd == "move":
        landed = move(args.task, args.to, args.by, args.note, args.force)
        print(f"{args.task.upper()} → {STAGE[landed]['lane']}")
    elif args.cmd in ("section", "thread", "set"):
        with vault_lock():
            meta, body = read_task(args.task)
            if args.cmd == "section":
                body = set_section(body, args.name, read_text_arg(args.text, args.file), args.append)
                what = f"wrote ## {args.name}"
            elif args.cmd == "thread":
                body = append_thread(body, args.by, args.msg)
                what = f"thread message ({args.by})"
            else:
                meta[args.field] = int(args.value) if args.field == "tokens_used" else args.value
                what = f"set {args.field}"
            meta["updated"] = now()
            write_task(meta, body)
            render_board()
            write_dashboard()
            git_commit(f"[{meta['id']}] {what}")
        print(f"{meta['id']}: {what}")
    elif args.cmd == "show":
        print(task_path(args.task).read_text())
    elif args.cmd == "list":
        for meta in all_tasks():
            print(f"{meta['id']}  {STAGE[meta['status']]['lane']:<22} {meta['assignee']:<9} "
                  f"iter {meta.get('iteration', 0)}  {meta['title']}")
    elif args.cmd == "sync":
        for message in sync():
            print(message)
    elif args.cmd == "render":
        with vault_lock():
            render_board()
            write_dashboard()
    elif args.cmd == "check":
        on_board = read_board_lanes()
        bad = [m["id"] for m in all_tasks() if on_board.get(m["id"]) != m["status"]]
        print("✅ board and notes are in sync" if not bad else f"❌ out of sync: {', '.join(bad)}")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
