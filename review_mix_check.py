#!/usr/bin/env python3.13
"""review-mix-check — Deterministic Kitagawa / Simpson's Paradox Rating-Drop Decomposer (MIT License).

Zero external dependencies (Python 3.13 stdlib).
Separates a true within-release rating regression from a reviewer-mix shift across any CSV
containing columns: period (before|after), rating (1..5), group (e.g. build/length bucket).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

__version__ = "1.0.0"


def decompose_mix(rows: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, dict[str, list[float]]] = {"before": defaultdict(list), "after": defaultdict(list)}
    for idx, r in enumerate(rows, start=1):
        per = str(r.get("period", "")).strip().lower()
        if per not in buckets:
            continue
        grp = str(r.get("group", "default")).strip() or "default"
        try:
            rating = float(r["rating"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Row {idx}: invalid rating value") from exc
        if not math.isfinite(rating) or rating < 1.0 or rating > 5.0:
            raise ValueError(f"Row {idx}: rating {rating} out of valid 1..5 range")
        buckets[per][grp].append(rating)

    all_b = [v for vals in buckets["before"].values() for v in vals]
    all_a = [v for vals in buckets["after"].values() for v in vals]
    if not all_b or not all_a:
        raise ValueError("Both 'before' and 'after' periods must contain at least 1 review")

    n_b, n_a = len(all_b), len(all_a)
    avg_b = sum(all_b) / n_b
    avg_a = sum(all_a) / n_a
    obs_delta = avg_a - avg_b

    groups = sorted(set(buckets["before"]) | set(buckets["after"]))
    mix_effect = 0.0
    within_effect = 0.0
    breakdown = []
    for g in groups:
        vb = buckets["before"].get(g, [])
        va = buckets["after"].get(g, [])
        sb = len(vb) / n_b
        sa = len(va) / n_a
        mb = (sum(vb) / len(vb)) if vb else avg_b
        ma = (sum(va) / len(va)) if va else avg_a
        # Exact symmetrical Kitagawa identity: obs_delta == within_effect + mix_effect
        within_g = 0.5 * (sb + sa) * (ma - mb)
        mix_g = 0.5 * (mb + ma) * (sa - sb)
        within_effect += within_g
        mix_effect += mix_g
        breakdown.append({
            "group": g,
            "n_before": len(vb), "n_after": len(va),
            "share_before": round(sb * 100, 1), "share_after": round(sa * 100, 1),
            "avg_before": round(mb, 3), "avg_after": round(ma, 3),
        })

    if abs(obs_delta) < 0.05:
        verdict = "flat"
    elif obs_delta < 0 and (within_effect >= 0 or abs(within_effect) < abs(mix_effect) * 0.5):
        verdict = "mostly_mix_noise"
    elif obs_delta < 0:
        verdict = "real_regression"
    else:
        verdict = "improvement"

    return {
        "n_before": n_b,
        "n_after": n_a,
        "avg_before": round(avg_b, 4),
        "avg_after": round(avg_a, 4),
        "observed_delta": round(obs_delta, 4),
        "within_group_delta": round(within_effect, 4),
        "mix_shift_delta": round(mix_effect, 4),
        "identity_error": round(abs(obs_delta - (within_effect + mix_effect)), 8),
        "verdict": verdict,
        "groups": breakdown,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Simpson's Paradox / Kitagawa App-Review Mix Decomposer")
    ap.add_argument("--version", action="version", version=f"review-mix-check {__version__}")
    ap.add_argument("--csv", required=True, help="CSV with columns: period,rating,group")
    args = ap.parse_args(argv)
    try:
        with Path(args.csv).open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        print(json.dumps(decompose_mix(rows), indent=2))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
