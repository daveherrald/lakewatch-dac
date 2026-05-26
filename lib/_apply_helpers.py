#!/usr/bin/env python3
"""Internal helpers for apply-env.sh and teardown-demo-state.sh.

Each subcommand reads its inputs from argv or stdin, never from a string
that was concatenated in shell. This keeps a hostile filename or YAML
value (e.g. one containing a single quote or a Python statement) from
breaking out of a `python3 -c "..."` literal and executing.

Subcommands:
  display <yaml-path>
      Print metadata.displayName from a detection YAML.

  inject-name <yaml-in> <name> <yaml-out>
      Read <yaml-in>, set metadata.name = <name>, write to <yaml-out>.

  in-grace
      Read a Lakewatch `list rule --output json` payload from stdin,
      consult grace.py, and print the displayName of every rule
      currently in grace, one per line.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def _display(yaml_path: str) -> None:
    with open(yaml_path, "r") as fh:
        doc = yaml.safe_load(fh)
    print(doc["metadata"]["displayName"])


def _inject_name(src_path: str, name: str, dst_path: str) -> None:
    with open(src_path, "r") as fh:
        doc = yaml.safe_load(fh)
    doc.setdefault("metadata", {})["name"] = name
    with open(dst_path, "w") as fh:
        yaml.safe_dump(doc, fh, sort_keys=False)


def _in_grace() -> None:
    import grace  # noqa: E402  (sys.path was prepared above)

    payload = json.load(sys.stdin)
    items = payload.get("items", []) or []
    policy = grace.load_policy()
    for item in items:
        status = grace.evaluate(item, policy)
        if status.in_grace:
            print(item["metadata"]["displayName"])


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(f"usage: {argv[0]} <display|inject-name|in-grace> [args...]", file=sys.stderr)
        return 2

    cmd = argv[1]
    rest = argv[2:]

    if cmd == "display":
        if len(rest) != 1:
            print("usage: display <yaml-path>", file=sys.stderr)
            return 2
        _display(rest[0])
        return 0

    if cmd == "inject-name":
        if len(rest) != 3:
            print("usage: inject-name <yaml-in> <name> <yaml-out>", file=sys.stderr)
            return 2
        _inject_name(rest[0], rest[1], rest[2])
        return 0

    if cmd == "in-grace":
        _in_grace()
        return 0

    print(f"unknown subcommand: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
