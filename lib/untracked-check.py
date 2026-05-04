#!/usr/bin/env python3
"""Flag workspace rules that have no source YAML in detections/.

Mechanism: list every rule in the workspace, drop the ones whose
displayName matches a detection in detections/, report the remainder.
Catches the case where someone created a rule in the UI from scratch
instead of opening a PR.

Caveat: every rule already in the workspace before Detection-as-Code
adoption will show up here. To suppress those, list their displayNames
one per line in .lakewatch/untracked-ignore. The expected onboarding
flow is: run untracked-check, decide for each rule whether to import
into detections/ or add to the ignore file.

Usage:
  lib/untracked-check.py <profile>

Exit codes:
  0   no untracked rules
  1   one or more untracked rules
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: untracked-check.py <profile>", file=sys.stderr)
        return 2
    profile = sys.argv[1]

    repo = Path(__file__).resolve().parent.parent
    sources = sorted(repo.glob("detections/**/*.yaml"))
    managed: set[str] = set()
    for src in sources:
        try:
            display = yaml.safe_load(src.read_text())["metadata"]["displayName"]
        except (KeyError, TypeError):
            continue
        managed.add(display)

    ignore_path = repo / ".lakewatch" / "untracked-ignore"
    ignored: set[str] = set()
    if ignore_path.exists():
        ignored = {
            line.strip()
            for line in ignore_path.read_text().splitlines()
            if line.strip() and not line.startswith("#")
        }

    out = subprocess.check_output(
        ["lakewatch", "--profile", profile, "list", "rule", "--output", "json"],
        text=True,
    )
    items = json.loads(out).get("items", [])

    untracked: list[tuple[str, str]] = []
    for it in items:
        meta = it.get("metadata") or {}
        display = meta.get("displayName")
        rl = meta.get("name")
        if not display or display in managed or display in ignored:
            continue
        untracked.append((display, rl or ""))

    if not untracked:
        print("ok: every workspace rule has a source YAML in detections/")
        return 0

    print(f"{len(untracked)} workspace rule(s) without a source YAML:")
    for display, rl in sorted(untracked):
        print(f"  {rl}\t{display}")
    print()
    print("To resolve each one, either:")
    print("  - import it: lakewatch get rule <rl-id> > detections/<tactic>/<slug>.yaml")
    print("  - or add the displayName to .lakewatch/untracked-ignore")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
