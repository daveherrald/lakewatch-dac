#!/usr/bin/env python3
"""Compare every detection in detections/ against the workspace state.

For each rule the source YAML defines, walk every field in the source and
check whether the workspace's `lakewatch get rule` returns the same value.
Server-managed fields (createdTimestamp, version, rl-* name, bucketId,
etc.) are not in the source YAML, so they are never compared. The result
is "if the source says it, the workspace must match."

Exits non-zero if any field differs, and prints a per-field report:

  detections/credential-access/credential-stuffing.yaml
    spec.schedule.enabled: workspace=False  git=True

Usage:
  lib/drift-check.py <profile>
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grace as grace_lib  # noqa: E402


def fetch_rules(profile: str) -> dict[str, dict]:
    out = subprocess.check_output(
        ["lakewatch", "--profile", profile, "list", "rule", "--output", "json"],
        text=True,
    )
    items = json.loads(out).get("items", [])
    return {
        it["metadata"]["displayName"]: it
        for it in items
        if it.get("metadata", {}).get("displayName")
    }


def walk(source, remote, path: str, diffs: list[str]) -> None:
    """Recursively compare source against remote. Only paths in source matter."""
    if isinstance(source, dict):
        if not isinstance(remote, dict):
            diffs.append(f"  {path}: workspace={remote!r}  git={source!r}")
            return
        for k, v in source.items():
            walk(v, remote.get(k), f"{path}.{k}" if path else k, diffs)
    elif isinstance(source, list):
        if not isinstance(remote, list) or len(remote) != len(source):
            diffs.append(f"  {path}: workspace={remote!r}  git={source!r}")
            return
        for i, (s, r) in enumerate(zip(source, remote)):
            walk(s, r, f"{path}[{i}]", diffs)
    else:
        if normalize_scalar(source) != normalize_scalar(remote):
            diffs.append(f"  {path}: workspace={remote!r}  git={source!r}")


def normalize_scalar(v):
    """Spark / YAML round-trip can normalize whitespace in SQL blocks; strip."""
    if isinstance(v, str):
        return v.strip()
    return v


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: drift-check.py <profile>", file=sys.stderr)
        return 2
    profile = sys.argv[1]

    repo = Path(__file__).resolve().parent.parent
    sources = sorted(repo.glob("detections/**/*.yaml"))
    if not sources:
        print("no detections/, nothing to check")
        return 0

    remote = fetch_rules(profile)
    policy = grace_lib.load_policy(repo)

    failing_drift = False
    grace_only = False
    missing: list[str] = []
    for src_path in sources:
        src = yaml.safe_load(src_path.read_text())
        display = (src.get("metadata") or {}).get("displayName")
        if not display:
            continue
        if display not in remote:
            missing.append(f"{src_path.relative_to(repo)} (displayName={display!r})")
            continue

        diffs: list[str] = []
        walk(src, remote[display], "", diffs)
        if not diffs:
            continue

        gs = grace_lib.evaluate(remote[display], policy)
        header = str(src_path.relative_to(repo))
        if gs.in_grace:
            grace_only = True
            print(f"{header}  {grace_lib.format_note(gs)}")
        else:
            failing_drift = True
            print(header)
        for line in diffs:
            print(line)

    if missing:
        failing_drift = True
        print("\nmissing in workspace:")
        for m in missing:
            print(f"  {m}")

    if failing_drift:
        return 1
    if grace_only:
        print("\nok: drift detected but within grace window for trusted users")
        return 0
    print("ok: workspace matches every detection in detections/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
