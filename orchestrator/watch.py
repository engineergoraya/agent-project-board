#!/usr/bin/env python3
"""watch.py — live terminal view of the board (make watch). Read-only; refreshes every second."""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from rich.columns import Columns
from rich.console import Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import board  # noqa: E402

LANE_COLOR = {"spec": "white", "planning": "cyan", "questions": "magenta", "building": "yellow",
              "review": "blue", "human_review": "green", "done": "bright_black"}


def lanes() -> Columns:
    tasks = board.all_tasks()
    panels = []
    for stage in board.STAGES:
        cards = [t for t in tasks if t["status"] == stage["key"]]
        body = Text()
        for t in cards:
            body.append(f"{t['id']}\n", style="bold")
            body.append(f"{t['title'][:22]}\n")
            body.append(f"{board.AVATAR.get(t['assignee'], '')} {t['assignee']}"
                        f"  it{t.get('iteration', 0)}\n", style="dim")
            if t.get("escalated"):
                body.append("⚠ escalated\n", style="red")
            body.append("\n")
        panels.append(Panel(body or Text("—", style="dim"), title=stage["lane"], width=26,
                            border_style=LANE_COLOR[stage["key"]]))
    return Columns(panels)


def recent_thread(limit: int = 8) -> Table:
    rows = []
    for path in board.TASKS.glob("TASK-*.md"):
        thread = path.read_text().split("## Agent Thread", 1)[-1]
        for line in thread.splitlines():
            m = re.match(r"- \*\*(.+?)\*\* · (.+)", line)
            if m:
                rows.append((m.group(1), path.stem, m.group(2).replace("**", "")))
    table = Table(title="🧵 Agent Thread (latest)", expand=True, show_header=False)
    for when, task, text in sorted(rows)[-limit:]:
        table.add_row(when[11:], task, text[:140])
    return table


def recent_commits(limit: int = 5) -> Text:
    out = subprocess.run(["git", "-C", str(ROOT), "log", f"-{limit}", "--format=%h %s", "--", "vault"],
                         capture_output=True, text=True, check=False).stdout
    return Text("📜 git audit trail\n" + out, style="dim")


def view() -> Group:
    tasks = board.all_tasks()
    tokens = sum(int(t.get("tokens_used") or 0) for t in tasks)
    header = Text(f"🗂️  Agent Project Board   ·   {len(tasks)} task(s)   ·   {tokens:,} tokens   ·   ",
                  style="bold")
    header.append("💰 $0.00 spent", style="bold green")
    return Group(header, lanes(), recent_thread(), recent_commits())


if __name__ == "__main__":
    with Live(view(), refresh_per_second=2, screen=True) as live:
        try:
            while True:
                time.sleep(1)
                live.update(view())
        except KeyboardInterrupt:
            pass
