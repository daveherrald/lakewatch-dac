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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grace as grace_lib  # noqa: E402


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
    current_full = {
        it["metadata"]["displayName"]: it
        for it in items
        if (it.get("metadata") or {}).get("displayName")
    }
    policy = grace_lib.load_policy(repo)

    touched: list[tuple[str, int, int, grace_lib.GraceState]] = []
    deleted: list[str] = []
    for display, expected_v in expected.items():
        item = current_full.get(display)
        if item is None:
            deleted.append(display)
            continue
        cur = item.get("metadata", {}).get("version")
        if cur is not None and cur > expected_v:
            gs = grace_lib.evaluate(item, policy)
            touched.append((display, expected_v, cur, gs))

    if not (touched or deleted):
        print("ok: no rules touched since last apply")
        return 0

    failing = bool(deleted)
    if touched:
        print("rules edited in the workspace since last CI apply:")
        for display, exp, cur, gs in touched:
            n = cur - exp
            line = f"  {display}: ci_applied=v{exp}  workspace=v{cur}  ({n} edit{'s' if n != 1 else ''})"
            if gs.in_grace:
                line += f"  {grace_lib.format_note(gs)}"
            else:
                failing = True
            print(line)
    if deleted:
        if touched:
            print()
        print("rules removed from the workspace since last CI apply:")
        for d in deleted:
            print(f"  {d}")

    if failing:
        return 1
    print("\nok: edits within grace window for trusted users")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
