# review-mix-check

Zero-dependency Python 3.13 CLI implementing exact **Kitagawa / Simpson's Paradox decomposition** for App Store & Google Play rating drops.

Separates a **real within-release rating regression** (`within_group_delta`) from a **reviewer-mix shift** (`mix_shift_delta`) with exact mathematical identity:

```text
observed_delta == within_group_delta + mix_shift_delta
```

- **Local B2B review analysis pilot:** [App-Review Churn Audit Pilot](https://www.stevenkramp.de/app-review-check/)

## Quick Start

```bash
python3 review_mix_check.py --csv examples/simpson_paradox_reviews.csv
```

Required CSV columns:
- `period`: `before` or `after`
- `rating`: numeric star rating (`1`..`5`)
- `group`: cohort label (e.g., `short_review`, `long_review`, `ios`, `android`, or build version)

## Verdicts

- `mostly_mix_noise`: headline average fell, yet within-group ratings barely moved (mix shift dominates)
- `real_regression`: true within-group star ratings dropped
- `improvement`: observed rating increased
- `flat`: `|observed_delta| < 0.05`

## Run Tests

```bash
python3 -B -W error -m unittest discover -s tests -v
```

- **Dependencies:** None (Python 3.13 stdlib only)
- **License:** MIT
