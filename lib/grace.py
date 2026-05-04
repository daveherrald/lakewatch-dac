"""Shared grace-window helper for drift-check, touch-check, apply-env.

A rule is "in grace" when ALL of these are true:
  1. metadata.modifiedBy matches a trusted_user in grace-policy.yaml
  2. metadata.modifiedTimestamp is after the last CI apply (so the edit
     happened out-of-band, not as part of CI itself — same user, but
     CI's own writes shouldn't count)
  3. The edit is younger than grace_seconds

Callers use this to soften their behavior during the window: report
divergence as a note instead of a failure, skip reconciliation, etc.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple, Optional

import yaml


class GraceState(NamedTuple):
    in_grace: bool
    expires_at: Optional[datetime]
    modified_by: Optional[str]


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_policy(repo: Optional[Path] = None) -> dict:
    repo = repo or _repo_root()
    p = repo / ".lakewatch" / "grace-policy.yaml"
    if not p.exists():
        return {"trusted_users": [], "grace_seconds": 0}
    return yaml.safe_load(p.read_text()) or {"trusted_users": [], "grace_seconds": 0}


def load_last_apply(repo: Optional[Path] = None) -> Optional[datetime]:
    """Return the timestamp of the most recent successful apply-env run."""
    repo = repo or _repo_root()
    p = repo / ".lakewatch" / "applied-versions.json"
    if not p.exists():
        return None
    try:
        ts = json.loads(p.read_text()).get("generated_at")
        return datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None
    except (ValueError, json.JSONDecodeError):
        return None


def evaluate(remote_rule: dict, policy: Optional[dict] = None,
             last_apply: Optional[datetime] = None,
             now: Optional[datetime] = None) -> GraceState:
    """Decide whether the remote rule's last edit is within the grace window."""
    policy = policy if policy is not None else load_policy()
    trusted = set(policy.get("trusted_users") or [])
    grace_s = int(policy.get("grace_seconds") or 0)
    if not trusted or grace_s <= 0:
        return GraceState(False, None, None)

    meta = (remote_rule or {}).get("metadata") or {}
    modified_by = meta.get("modifiedBy")
    modified_ts = meta.get("modifiedTimestamp")
    if not modified_by or modified_by not in trusted or not modified_ts:
        return GraceState(False, None, modified_by)

    try:
        ts = datetime.fromisoformat(modified_ts.replace("Z", "+00:00"))
    except ValueError:
        return GraceState(False, None, modified_by)

    # The edit must be AFTER the last CI apply, otherwise it's just CI's
    # own write reflecting back at us.
    last_apply = last_apply if last_apply is not None else load_last_apply()
    if last_apply is not None and ts <= last_apply:
        return GraceState(False, None, modified_by)

    now = now or datetime.now(timezone.utc)
    expires = ts + timedelta(seconds=grace_s)
    return GraceState(now < expires, expires, modified_by)


def format_note(state: GraceState) -> str:
    """One-line tag for CLI output, e.g. '[GRACE: user@x expires 2026-05-04T20:00Z]'."""
    if not state.in_grace or not state.expires_at:
        return ""
    expires = state.expires_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    return f"[GRACE: {state.modified_by} expires {expires}]"
