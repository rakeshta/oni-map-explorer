#!/usr/bin/env python3
"""Refuse git add of a Klei worldgen snapshot."""

from __future__ import annotations

import json
import re
import subprocess
import sys

SNAPSHOT = re.compile(r"snapshot[^/\s]*\.bin|worldgen-snapshot", re.IGNORECASE)
FORCE = re.compile(r"(?:^|\s)(?:-f|--force)(?:\s|$)")
GIT_ADD = re.compile(r"(?:^|[;&|]\s*)git\s+add\b")


def deny(reason: str) -> None:
    print(
        json.dumps(
            {
                "permission": "deny",
                "user_message": "Blocked git add of a worldgen snapshot. That file is Klei's data and stays gitignored.",
                "agent_message": reason,
            }
        )
    )


def ignored_snapshot(command: str) -> bool:
    if not FORCE.search(command):
        return False
    found = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard"],
        check=False,
        capture_output=True,
        text=True,
    )
    return any(SNAPSHOT.search(line) for line in found.stdout.splitlines())


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        payload = {}
    command = str(payload.get("command") or "")

    if GIT_ADD.search(command) and (SNAPSHOT.search(command) or ignored_snapshot(command)):
        deny(
            "git add included a worldgen snapshot or used --force while an ignored snapshot is present. "
            "Leave the file gitignored. oni-map-core embeds it at build time from ONIWORLDGEN_SNAPSHOT."
        )
        return 0

    print(json.dumps({"permission": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
