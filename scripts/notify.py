#!/usr/bin/env python3
"""notify.py — tell the human that the Builder has questions.

* Telegram configured (TELEGRAM_BOT_TOKEN in .env): send the questions through the Hermes
  messaging gateway with `hermes -p builder send --to telegram`. You reply in Telegram; the
  Builder's Hermes gateway receives the reply and writes it into the note (see its SOUL.md).
* Not configured: a macOS notification asks you to answer inside the note and tick
  `- [x] answered`.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

HERMES = shutil.which("hermes") or str(Path.home() / ".local" / "bin" / "hermes")


def ask_human(task_id: str, title: str, questions: str, env: dict) -> str:
    """Send the questions; returns how they were sent (for the Agent Thread)."""
    if env.get("TELEGRAM_BOT_TOKEN"):
        body = (f"{questions}\n\nReply in this chat starting with “{task_id}”, e.g.\n"
                f"{task_id} A1: … A2: …")
        result = subprocess.run(
            [HERMES, "-p", "builder", "send", "--to", "telegram", "--quiet",
             "--subject", f"❓ {task_id} · {title} — the Builder has questions", body],
            env=env, capture_output=True, text=True, check=False)
        if result.returncode == 0:
            return "Telegram (Hermes gateway)"
        print(f"notify: telegram send failed: {result.stderr.strip()[:200]}")
    message = f"{task_id} has questions — answer in the note and tick “answered”."
    subprocess.run(["osascript", "-e",
                    f'display notification "{message}" with title "Agent Board ❓" sound name "Glass"'],
                   check=False, capture_output=True)
    return "the task note (answer there and tick `- [x] answered`)"
