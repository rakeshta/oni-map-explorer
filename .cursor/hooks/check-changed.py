#!/usr/bin/env python3
"""Run the checks that match the current diff. Used by the agent stop hook."""

from __future__ import annotations

import json
import os
import subprocess
import sys

MAX_OUTPUT = 6000


def consume_stdin() -> None:
    try:
        sys.stdin.read()
    except Exception:
        pass


def changed_files(root: str) -> list[str]:
    diff = subprocess.run(
        ["git", "diff", "--name-only", "HEAD"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    names = []
    for blob in (diff.stdout, untracked.stdout):
        names.extend(line.strip() for line in blob.splitlines() if line.strip())
    return names


def select(paths: list[str]) -> set[str]:
    checks: set[str] = set()
    root_js = {
        "package.json",
        "pnpm-lock.yaml",
        "pnpm-workspace.yaml",
        "tsconfig.base.json",
        "eslint.config.js",
    }
    for path in paths:
        if path in root_js:
            checks.update({"domain", "mobile", "web", "desktop"})
        elif path.startswith("packages/domain/") or path.startswith("packages/ports/"):
            checks.add("domain")
        elif path.startswith("apps/mobile/"):
            checks.add("mobile")
        elif path.startswith("apps/web/"):
            checks.add("web")
        elif path.startswith("apps/desktop/src-tauri/") or path.startswith("crates/"):
            checks.add("rust")
        elif path.startswith("apps/desktop/"):
            checks.add("desktop")
        elif path in {"Cargo.toml", "Cargo.lock", "rust-toolchain.toml"} or path.startswith(
            ".cargo/"
        ):
            checks.add("rust")
    return checks


def run(root: str, args: list[str]) -> tuple[int, str]:
    env = os.environ.copy()
    cargo_bin = os.path.expanduser("~/.cargo/bin")
    env["PATH"] = cargo_bin + os.pathsep + env.get("PATH", "")
    completed = subprocess.run(
        args,
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    output = (completed.stdout + completed.stderr).strip()
    if len(output) > MAX_OUTPUT:
        output = output[-MAX_OUTPUT:]
    return completed.returncode, output


def main() -> int:
    consume_stdin()
    root = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not root:
        print("{}")
        return 0

    checks = select(changed_files(root))
    commands = {
        "domain": [
            ["pnpm", "--filter", "@oni-me/ports", "--filter", "@oni-me/domain", "typecheck"],
            ["pnpm", "--filter", "@oni-me/domain", "test"],
        ],
        "mobile": [
            ["pnpm", "--filter", "@oni-me/mobile", "typecheck"],
            ["pnpm", "--filter", "@oni-me/mobile", "test"],
            ["pnpm", "--filter", "@oni-me/mobile", "lint"],
        ],
        "web": [["pnpm", "--filter", "@oni-me/web", "typecheck"]],
        "desktop": [["pnpm", "--filter", "@oni-me/desktop", "typecheck"]],
        "rust": [
            ["cargo", "test", "--workspace"],
            ["cargo", "lint"],
        ],
    }

    failures: list[str] = []
    for name in ("domain", "mobile", "web", "desktop", "rust"):
        if name not in checks:
            continue
        for args in commands[name]:
            code, output = run(root, args)
            if code != 0:
                shown = " ".join(args)
                failures.append(f"{shown} exited {code}\n{output}")

    if not failures:
        print("{}")
        return 0

    message = (
        "The stop hook ran the checks for this diff and they failed. "
        "Fix the failures. Do not weaken or skip the checks.\n\n"
        + "\n\n".join(failures)
    )
    print(json.dumps({"followup_message": message}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
