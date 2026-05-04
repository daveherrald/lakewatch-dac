#!/usr/bin/env python3
"""Detect rules that were modified in the workspace since the last CI apply.

Mechanism: every `apply-env.sh` run snapshots each rule's metadata.version
to .lakewatch/applied-versions.json. Touch-check fetches current versions
and flags any rule whose workspace version is higher than the snapshot,
which means somebody edited it through the UI or API after CI last ran.

This catches the *event* of an out-of-band change. It does not say what
changed (use drift-check.py for that). It does catch edits that were
later reverted to match Git, which a content diff would miss.

Usage:
  lib/touch-check.py <profile>

Exit codes:
  0   no untracked edits since last apply
  1   one or more rules were touched in the workspace
  2   no snapshot file (run apply-env.sh first)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: touch-check.py <profile>", file=sys.stderr)
        return 2
    profile = sys.argv[1]

    repo = Path(__file__).resolve().parent.parent
    state_path = repo / ".lakewatch" / "applied-versions.json"
    if not state_path.exists():
        print(f"no snapshot at {state_path}; run apply-env.sh first", file=sys.stderr)
        return 2

    state = json.loads(state_path.read_text())
    expected = state.get("rules") or {}
    if state.get("profile") and state["profile"] != profile:
        print(
            f"snapshot is for profile '{state['profile']}' but you asked for "
            f"'{profile}'; run apply-env.sh against this profile first",
            file=sys.stderr,
        )
        return 2

    out = subprocess.check_output(
        ["lakewatch", "--profile", profile, "list", "rule", "--output", "json"],
        text=True,
    )
    items = json.loads(out).get("items", [])
    current = {
        it["metadata"]["displayName"]: it["metadata"].get("version")
        for it in items
        if (it.get("metadata") or {}).get("displayName")
    }

    touched: list[tuple[str, int, int]] = []
    deleted: list[str] = []
    for display, expected_v in expected.items():
        cur = current.get(display)
        if cur is None:
            deleted.append(display)
        elif cur > expected_v:
            touched.append((display, expected_v, cur))

    if not (touched or deleted):
        print("ok: no rules touched since last apply")
        return 0

    if touched:
        print("rules edited in the workspace since last CI apply:")
        for display, exp, cur in touched:
            print(f"  {display}: ci_applied=v{exp}  workspace=v{cur}  ({cur - exp} edit{'s' if cur - exp != 1 else ''})")
    if deleted:
        if touched:
            print()
        print("rules removed from the workspace since last CI apply:")
        for d in deleted:
            print(f"  {d}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
