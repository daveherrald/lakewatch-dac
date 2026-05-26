# Security Policy

## Supported Versions

This repository is a reference implementation, not a versioned product. Security
issues found on `main` are in scope. Forks are out of scope; please patch in
your own fork.

## Reporting a Vulnerability

If you find a security issue, please open a [GitHub Security Advisory](https://github.com/daveherrald/lakewatch-dac/security/advisories/new)
on this repository. Do not file a public issue or PR with details that would
let a third party exploit the bug before a fix lands.

If GitHub Security Advisories are not available to you, email
`dave.herrald@databricks.com` with `[lakewatch-dac security]` in the subject.
Please do not send PoC details over Slack or a public channel.

We will acknowledge receipt within five business days.

## Scope

In scope:

- GitHub Actions workflows in `.github/workflows/`
- Shell and Python helpers in `lib/`, `demo/`, and `tests/`
- The detection YAML schema (if it allows unsafe SQL injection into a real
  warehouse via crafted PR content)

Out of scope:

- Vulnerabilities in the upstream `lakewatch` CLI, the Databricks platform, or
  any third-party GitHub Action. Report those to the upstream project.
- Hardcoded references to a workspace hostname. Workspace URLs are not
  considered sensitive in this project.
- Issues in old recordings (`recordings/videos/*.mp4`, `recordings/gifs/*.gif`)
  that have since been corrected on `main`.

## Disclosure

We aim to release a fix within 30 days of acknowledgement. We will credit the
reporter in the release notes unless you ask us not to.
