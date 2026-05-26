#!/usr/bin/env python3
"""Redact secrets and reconnaissance-grade identifiers from stdin.

Used by the recordings so credentials and workspace identifiers never
land in a published GIF or MP4. Add new patterns here as they come up.
"""
import re
import sys

PATTERNS = [
    # Avoid using [] in replacements: YAML highlighters parse them as flow
    # sequences and dim the brackets, which makes the redaction look broken.
    (re.compile(r"[A-Za-z0-9._-]+@[A-Za-z0-9.-]+"), "REDACTED-USER"),
    (re.compile(r"s3://[A-Za-z0-9._-]+"), "s3://REDACTED-BUCKET"),
    # Databricks workspace hosts. AWS form (dbc-<hex>-<hex>.cloud.databricks.com)
    # and Azure form (adb-<digits>.<digits>.azuredatabricks.net) are
    # reconnaissance for an attacker even though they aren't credentials.
    (re.compile(r"dbc-[0-9a-f]+-[0-9a-f]+\.cloud\.databricks\.com"), "REDACTED-WORKSPACE.cloud.databricks.com"),
    (re.compile(r"adb-[0-9]+\.[0-9]+\.azuredatabricks\.net"), "REDACTED-WORKSPACE.azuredatabricks.net"),
    # Databricks PAT and service-principal tokens.
    (re.compile(r"dapi[a-zA-Z0-9]{30,}"), "REDACTED-DATABRICKS-PAT"),
    (re.compile(r"dkea[a-zA-Z0-9]{30,}"), "REDACTED-DATABRICKS-TOKEN"),
    # Defensive scrubs for credentials that could end up on screen if the
    # operator runs an `env`-style command or pastes from a password manager.
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "REDACTED-GITHUB-PAT"),
    (re.compile(r"ghs_[A-Za-z0-9]{36}"), "REDACTED-GITHUB-APP-TOKEN"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "REDACTED-AWS-ACCESS-KEY"),
    (re.compile(r"AIza[A-Za-z0-9_-]{35}"), "REDACTED-GOOGLE-API-KEY"),
    (re.compile(r"xox[bpars]-[A-Za-z0-9-]{10,}"), "REDACTED-SLACK-TOKEN"),
    (re.compile(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "REDACTED-JWT"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----"), "REDACTED-PRIVATE-KEY"),
]


def main() -> None:
    data = sys.stdin.read()
    for pattern, replacement in PATTERNS:
        data = pattern.sub(replacement, data)
    sys.stdout.write(data)


if __name__ == "__main__":
    main()
