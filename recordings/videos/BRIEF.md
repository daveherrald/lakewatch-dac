# Lakewatch Detection-as-Code — Demo brief for Claude Design

## What this is

A working reference repository showing how a security team manages
Lakewatch detection rules the same way they manage application code:
in Git, behind pull requests, with CI validation, automated deployment,
and reconciliation when the workspace drifts.

Every command in the video is real and runs against a live Databricks
workspace. No mocks.

## Files in this folder

| File | Use |
|---|---|
| `demo.mp4` | 5:50 deep cut of the full workflow. For the deck slide that links to the long version. |
| `highlight.mp4` | 1:37 highlight reel, just the punchline of each scene. For the deck slide that embeds inline. |
| `workflow.png` | Forward-path diagram (Git → PR → CI → dev → prod). For the slide that introduces "this is the GitOps loop." |
| `reconciliation.png` | Reverse-path diagram (workspace edit → 3 checks → grace decision OR operator triage). For the slide that introduces "this is what catches drift." |
| `poster.png` | Single still frame for the embedded video's poster. Shows the most novel moment: drift detected, but [GRACE] tag tolerates it. |

## Suggested deck structure

1. **Title slide.** "Detection-as-Code: managing Lakewatch rules with Git as the source of truth."
2. **Forward path slide.** Embed `workflow.png`. One line: "Engineer to PR to CI to dev to prod, gated by reviewer approval at the prod step."
3. **Reverse path slide.** Embed `reconciliation.png`. One line: "Workspace state is checked against Git. Trusted users get an 8h grace window before reconciliation overwrites their edit."
4. **Demo slide.** Embed `highlight.mp4` with `poster.png` as the cover. Tagline: "Every command in this video runs against a live Databricks workspace."
5. **Optional follow-up slide.** Link to `demo.mp4` for the deeper walkthrough.

## Highlight reel (1:37) scene-by-scene

| Time | Scene | What lands on screen |
|---|---|---|
| 0:00 | 01 overview | `bat README.md` showing repo structure |
| 0:07 | 02 detection | YAML rule with MITRE technique, severity, SQL body |
| 0:14 | 03 validate | `make validate` failing on a deliberate severity typo |
| 0:23 | 04 test | `make test` passing — fixtures replayed on Databricks SQL |
| 0:31 | 05 coverage | ATT&CK technique coverage table |
| 0:38 | 06 broken-pr | Linter catching three deliberate mistakes (severity, MITRE id, summary token) |
| 0:47 | 07 CI green | Screenshot: PR with validate.yml green + sticky bot ATT&CK comment |
| 0:54 | 08 deploy-dev | `apply-env.sh` upserting every detection to dev |
| 1:02 | 09 prod approval | Screenshot: GitHub Environment "Review pending deployments" modal |
| 1:09 | 10 drift + grace | `touch-check` and `drift-check` both showing `[GRACE: dave@... expires X]` and exiting 0 — a trusted user's 2am edit is tolerated |
| 1:22 | 10b untracked | `untracked-check` finding a UI-created rule with no source YAML |
| 1:29 | 11 rollback | Rule version increments from v6 to v7 on re-apply |

## Deep cut (5:50) — same scene order, full content

If the deck team wants to use the deep cut instead:

| Time | Scene | Highlights |
|---|---|---|
| 0:00 | 01 overview | `tree` of detections/lib/tests/.github + `bat README.md` |
| 0:20 | 02 detection | `bat detections/credential-access/password-spraying.yaml` |
| 0:34 | 03 validate | green → break severity → fail → fix → green |
| 1:15 | 04 test | `bat tests/fixtures/...` then `make test` |
| 1:45 | 05 coverage | `make coverage` |
| 1:55 | 06 broken-pr | `cp demo/broken-detection-example.yaml ...` then `make validate` |
| 2:26 | 07 CI green | screenshot |
| 2:36 | 08 deploy-dev | `cp impossible-travel-good ...` then `apply-env.sh` |
| 3:15 | 09 prod approval | screenshot |
| 3:25 | 10 drift + grace | touch-check + drift-check + apply-env (with [skip] line) |
| 4:11 | 10b untracked | untracked-check + delete + verify |
| 4:49 | 11 rollback | RULE_ID + version v6 → re-apply → v7 |

## Voiceover talking points (60s narration version)

> Detection rules live in Git, not in a UI. Engineers branch, edit YAML,
> open a pull request. Every PR runs schema validation, a unit-test pass
> against the real Databricks SQL engine, and posts an ATT&CK coverage
> diff as a comment. After review, merge auto-deploys to dev. Production
> is gated by an environment-protected approval.
>
> The workspace can still drift — someone edits a rule in the UI at 2am.
> Three checks catch it: touch-check sees the version bump, drift-check
> shows the field-level difference, untracked-check spots rules that
> never had a source YAML. Trusted on-call gets an 8-hour grace window;
> their edit is annotated, not reverted. After the window, the next
> apply reconciles. Untracked rules get triaged: import to Git, delete,
> or add to the ignore list. Rule versions increment on every accepted
> change, so rollback is just another commit.

## Re-cuts and edits

If the deck team wants a tighter or differently-ordered cut, the source
gifs are at `recordings/gifs/*.gif` in the public-once, now-private
GitHub repo `daveherrald/lakewatch-detections`. The stitching scripts
are in `recordings/bin/stitch.sh` (deep cut) and `recordings/bin/highlight.sh`
(highlight reel). Both rebuild from gifs in seconds.

Contact Dave Herrald (Cybersecurity GTM Lead, Databricks) for repo
access, raw gifs, or to commission a different edit.
