#!/usr/bin/env python3
"""Print a Markdown table of MITRE ATT&CK technique coverage across the repo.

Used by validate.yml in CI to produce a coverage summary as a PR comment.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import yaml


def main() -> int:
    root = Path("detections")
    if not root.is_dir():
        print("no detections/ directory found", file=sys.stderr)
        return 2

    by_technique: dict[str, list[str]] = defaultdict(list)
    rules = 0
    for yml in sorted(root.rglob("*.yaml")):
        rules += 1
        doc = yaml.safe_load(yml.read_text())
        techniques = (doc.get("spec", {}).get("metadata", {}) or {}).get("mitre") or []
        for entry in techniques:
            tid = entry.get("techniqueId")
            if tid:
                by_technique[tid].append(doc["metadata"]["displayName"])

    print(f"# ATT&CK Coverage")
    print()
    print(f"- Rules: {rules}")
    print(f"- Distinct techniques: {len(by_technique)}")
    print()
    print("| Technique | Rules |")
    print("|---|---|")
    for tid in sorted(by_technique):
        names = ", ".join(by_technique[tid])
        print(f"| `{tid}` | {names} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
