#!/usr/bin/env python3
"""Validate Lakewatch detection YAML files locally before they reach a workspace.

Runs a structural schema check, required-field check, and a few correctness
checks (MITRE technique format, severity/fidelity enum, summary template
references actual SELECT columns). Exits non-zero on any error.

Usage:
    lib/validate-detection.py detections/credential-access/password-spraying.yaml
    lib/validate-detection.py detections/  # walks recursively
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

VALID_SEVERITY = {"Informational", "Low", "Medium", "High", "Critical"}
VALID_FIDELITY = {"Development", "Investigative", "High", "Medium"}
VALID_CATEGORY = {"Static Signature", "Behavioral", "Threat Intelligence"}
MITRE_TID_RE = re.compile(r"^T\d{4}(\.\d{3})?$")
TEMPLATE_TOKEN_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
SQL_ALIAS_RE = re.compile(r"AS\s+([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)
SQL_BARE_COLUMN_RE = re.compile(r"SELECT\s+(.+?)\s+FROM", re.IGNORECASE | re.DOTALL)


class ValidationError(Exception):
    pass


def _required(node: dict, path: str, key: str):
    if key not in node:
        raise ValidationError(f"{path}: missing required field '{key}'")
    return node[key]


def _select_columns(sql: str) -> set[str]:
    """Best-effort extraction of column names usable in summary/context templates."""
    cols: set[str] = set()
    cols.update(m.group(1) for m in SQL_ALIAS_RE.finditer(sql))
    # Pull bare column references from the final SELECT block.
    for select_block in SQL_BARE_COLUMN_RE.findall(sql):
        for chunk in select_block.split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            # If it has " AS x" we already grabbed it; otherwise keep the token.
            if " AS " in chunk.upper():
                continue
            tail = chunk.split(".")[-1]
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tail):
                cols.add(tail)
    return cols


def validate_rule(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_text(encoding="utf-8")
    try:
        doc = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        return [f"{path}: invalid YAML: {exc}"]
    if not isinstance(doc, dict):
        return [f"{path}: top-level must be a mapping"]

    try:
        if doc.get("apiVersion") != "v1":
            errors.append(f"{path}: apiVersion must be 'v1'")
        if doc.get("kind") != "Rule":
            errors.append(f"{path}: kind must be 'Rule'")

        meta = _required(doc, str(path), "metadata")
        _required(meta, str(path) + ".metadata", "displayName")
        _required(meta, str(path) + ".metadata", "comment")
        if "name" in meta:
            errors.append(
                f"{path}: metadata.name must NOT be set when committing to repo "
                "(Lakewatch assigns the rl-* id; updates are tracked by displayName)"
            )

        spec = _required(doc, str(path), "spec")
        sm = _required(spec, str(path) + ".spec", "metadata")
        sev = _required(sm, str(path) + ".spec.metadata", "severity")
        fid = _required(sm, str(path) + ".spec.metadata", "fidelity")
        cat = _required(sm, str(path) + ".spec.metadata", "category")
        if sev not in VALID_SEVERITY:
            errors.append(f"{path}: severity '{sev}' not in {sorted(VALID_SEVERITY)}")
        if fid not in VALID_FIDELITY:
            errors.append(f"{path}: fidelity '{fid}' not in {sorted(VALID_FIDELITY)}")
        if cat not in VALID_CATEGORY:
            errors.append(f"{path}: category '{cat}' not in {sorted(VALID_CATEGORY)}")

        mitre = sm.get("mitre", [])
        if not mitre:
            errors.append(f"{path}: spec.metadata.mitre must list at least one ATT&CK technique")
        for entry in mitre:
            tid = entry.get("techniqueId", "")
            if not MITRE_TID_RE.match(tid):
                errors.append(f"{path}: MITRE techniqueId '{tid}' must look like T1234 or T1234.567")

        sched = _required(spec, str(path) + ".spec", "schedule")
        _required(sched, str(path) + ".spec.schedule", "atLeastEvery")
        if "enabled" not in sched:
            errors.append(f"{path}: spec.schedule.enabled must be set explicitly")

        sql = _required(_required(_required(spec, str(path) + ".spec", "input"), str(path) + ".spec.input", "batch"), str(path) + ".spec.input.batch", "sql")
        if not sql.strip():
            errors.append(f"{path}: spec.input.batch.sql is empty")

        output = _required(spec, str(path) + ".spec", "output")
        summary = _required(output, str(path) + ".spec.output", "summary")
        cols = _select_columns(sql)
        for token in TEMPLATE_TOKEN_RE.findall(summary):
            if token not in cols:
                errors.append(
                    f"{path}: summary references {{{token}}} but the SQL does not "
                    f"select a column with that name (got {sorted(cols)})"
                )
        for k, v in (output.get("context") or {}).items():
            if not isinstance(v, str):
                errors.append(f"{path}: output.context['{k}'] must be a string")
                continue
            for token in TEMPLATE_TOKEN_RE.findall(v):
                if token not in cols:
                    errors.append(
                        f"{path}: output.context['{k}'] references {{{token}}} "
                        f"which is not a SELECT column"
                    )
    except ValidationError as exc:
        errors.append(str(exc))
    return errors


def collect_yaml_files(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            out.extend(sorted(path.rglob("*.yaml")))
        elif path.is_file():
            out.append(path)
        else:
            raise SystemExit(f"not found: {p}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: validate-detection.py <file_or_dir> [...]", file=sys.stderr)
        return 2

    files = collect_yaml_files(argv[1:])
    if not files:
        print("no YAML files found", file=sys.stderr)
        return 2

    all_errors: list[str] = []
    for f in files:
        errs = validate_rule(f)
        if errs:
            all_errors.extend(errs)
        else:
            print(f"ok  {f}")

    if all_errors:
        print("\nERRORS:", file=sys.stderr)
        for err in all_errors:
            print(f"  {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
