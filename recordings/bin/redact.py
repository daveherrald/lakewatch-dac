#!/usr/bin/env python3
"""Redact email addresses and S3 bucket names from stdin.

Used by the recordings so emails and bucket identifiers never land in a
published GIF. Add new patterns here as they come up.
"""
import re
import sys

PATTERNS = [
    # Avoid using [] in replacements: YAML highlighters parse them as flow
    # sequences and dim the brackets, which makes the redaction look broken.
    (re.compile(r"[A-Za-z0-9._-]+@[A-Za-z0-9.-]+"), "REDACTED-USER"),
    (re.compile(r"s3://[A-Za-z0-9._-]+"), "s3://REDACTED-BUCKET"),
]


def main() -> None:
    data = sys.stdin.read()
    for pattern, replacement in PATTERNS:
        data = pattern.sub(replacement, data)
    sys.stdout.write(data)


if __name__ == "__main__":
    main()
