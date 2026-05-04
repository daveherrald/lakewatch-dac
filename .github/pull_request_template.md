<!-- Detection content PR template. Fill out everything before requesting review. -->

## What does this detection cover?

<!-- Plain English summary, 1-2 sentences. -->

## ATT&CK mapping

| Technique ID | Technique name |
|---|---|
| TXXXX(.YYY) |  |

## Severity, fidelity, category

- Severity: <!-- Informational | Low | Medium | High | Critical -->
- Fidelity: <!-- Development | Investigative | Medium | High -->
- Category: <!-- Static Signature | Behavioral | Threat Intelligence -->

## Test fixtures

- [ ] Added a fixture under `tests/fixtures/` showing a positive match.
- [ ] Added a fixture showing a confusable case that should NOT match (negative test).
- [ ] `python tests/run-tests.py` passes locally.

## Validation

- [ ] `python lib/validate-detection.py detections/` passes.
- [ ] Detection has been applied to the dev workspace and observed at least
      one cycle without errors in the rule's job logs.
- [ ] Expected false positive rate documented (link to dashboard / query).

## Tuning notes

<!-- Known confusables, suppression decisions, retention concerns. -->
