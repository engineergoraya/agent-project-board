#!/usr/bin/env python3
"""reset_target.py — close the agents' open PRs in the target repo and delete their branches,
so `make demo` can start clean. Only touches PRs whose branch starts with `task/`."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def target_repo() -> str:
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("TARGET_REPO="):
            return line.split("=", 1)[1].strip()
    sys.exit("TARGET_REPO missing in .env")


if __name__ == "__main__":
    repo = target_repo()
    prs = json.loads(subprocess.run(
        ["gh", "pr", "list", "-R", repo, "--state", "open", "--json", "number,headRefName,title"],
        capture_output=True, text=True, check=True).stdout)
    for pr in prs:
        if pr["headRefName"].startswith("task/"):
            subprocess.run(["gh", "pr", "close", str(pr["number"]), "-R", repo, "--delete-branch",
                            "--comment", "Closed by `make reset-target` (demo reset)."], check=False)
            print(f"closed #{pr['number']} {pr['title']}")
    workspace = ROOT / "workspace"
    if workspace.exists():
        subprocess.run(["rm", "-rf", str(workspace)], check=True)
        print("removed workspace/ (the agents re-clone the target repo)")
