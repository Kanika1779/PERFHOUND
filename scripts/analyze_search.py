"""Break run_search.py results down by how big the recorded change is (the table for the paper).

    python scripts/analyze_search.py results/search_v2 results/windows > results/search_v2/analysis.md

Groups (from the recordings only, never from a method's answer):
    detectable    calibration finds a change in >= half of the perfhound replays
    small         detectable and the culprit's own change is < 30 % (|log ratio| < log 1.3)
    big           detectable, >= 30 %
    no change     the good and bad ends do not differ on this machine (nothing to find)
"""

from __future__ import annotations

import csv
import glob
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

METHODS = ["bisect1", "bisect5", "pba_uniform", "pba_retrieval", "pba_llm", "hybrid_2026_10", "perfhound"]
B = lambda x: str(x).lower() in ("true", "1")


def _boot(values, n: int = 10000, seed: int = 1):
    """Mean and 95 % percentile interval, resampling the given per-case values with replacement."""
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choice(values) for _ in values) for _ in range(n))
    return statistics.mean(values), means[int(0.025 * n)], means[int(0.975 * n) - 1]


def main() -> int:
    search, windows = Path(sys.argv[1]), Path(sys.argv[2])
    rows = list(csv.DictReader(open(search / "runs.csv", encoding="utf-8")))
    ratio = {}
    for p in glob.glob(str(windows / "*.json")):
        w = json.load(open(p, encoding="utf-8"))
        c, k, s = w["commits"], w["culprit_index"], w["samples"]
        ratio[w["case_id"]] = statistics.mean(s[c[k]]) / statistics.mean(s[c[k - 1]])
    by = defaultdict(list)
    for r in rows:
        by[(r["case_id"], r["method"])].append(r)
    methods = [m for m in METHODS if any(k[1] == m for k in by)]
    cases = sorted({r["case_id"] for r in rows})
    nc = {c: statistics.mean(B(r["no_change"]) for r in by[(c, "perfhound")]) for c in cases}
    detect = [c for c in cases if nc[c] < 0.5]
    small = [c for c in detect if abs(math.log(ratio[c])) < math.log(1.3)]
    big = [c for c in detect if c not in small]
    none = [c for c in cases if c not in detect]

    print(f"# Search comparison by size of change\n\nsource: `{search}/runs.csv` "
          f"({len(cases)} cases, {len(rows) // max(len(cases) * len(methods), 1)} replays per case and method)\n")
    for name, group in (("All cases with a detectable change", detect), ("Small changes (< 30 %)", small),
                        ("Big changes (>= 30 %)", big), ("No change between good and bad on this machine", none)):
        print(f"## {name} — {len(group)} cases\n")
        print("| method | correct | wrong + confident | unresolved | said no change | mean runs | median runs |")
        print("|---|---|---|---|---|---|---|")
        for m in methods:
            rs = [r for c in group for r in by[(c, m)]]
            if not rs:
                continue
            f = lambda k: statistics.mean(B(r[k]) for r in rs)
            runs = [float(r["runs"]) for r in rs]
            print(f"| {m} | {f('correct'):.3f} | {f('false_loc'):.3f} | {f('unresolved'):.3f} | {f('no_change'):.3f} "
                  f"| {statistics.mean(runs):.1f} | {statistics.median(runs):.1f} |")
        print()
    print("## Case-level 95 % confidence intervals (cluster bootstrap over cases)\n")
    print("Replays of one case are not independent histories, so every interval resamples CASES (10 000 times);")
    print("each case counts once, with its mean over replays. 'cases wrong' = cases with >= 1 wrong confident answer.\n")
    for name, group in (("detectable", detect), ("small", small), ("no change", none)):
        if not group:
            continue
        print(f"**{name}** ({len(group)} cases)\n")
        print("| method | correct % [95 % CI] | wrong + confident % [95 % CI] | runs [95 % CI] | cases wrong |")
        print("|---|---|---|---|---|")
        for m in methods:
            cor = [statistics.mean(B(r["correct"]) for r in by[(c, m)]) for c in group]
            wr = [statistics.mean(B(r["false_loc"]) for r in by[(c, m)]) for c in group]
            rn = [statistics.mean(float(r["runs"]) for r in by[(c, m)]) for c in group]
            a, f, n = _boot(cor), _boot(wr), _boot(rn)
            print(f"| {m} | {a[0]*100:.1f} [{a[1]*100:.1f}, {a[2]*100:.1f}] | {f[0]*100:.1f} [{f[1]*100:.1f}, {f[2]*100:.1f}] "
                  f"| {n[0]:.1f} [{n[1]:.1f}, {n[2]:.1f}] | {sum(v > 0 for v in wr)}/{len(group)} |")
        print()
    if "perfhound" in methods and "bisect1" in methods and detect:
        d = [statistics.mean(B(r["false_loc"]) for r in by[(c, "bisect1")]) -
             statistics.mean(B(r["false_loc"]) for r in by[(c, "perfhound")]) for c in detect]
        m, lo, hi = _boot(d)
        print(f"Paired, detectable cases: git bisect minus Perfhound wrong-confident rate = {m*100:.1f} points "
              f"[95 % CI {lo*100:.1f}, {hi*100:.1f}].")
    if "perfhound" in methods and "bisect5" in methods and detect:
        d = [statistics.mean(float(r["runs"]) for r in by[(c, "bisect5")]) -
             statistics.mean(float(r["runs"]) for r in by[(c, "perfhound")]) for c in detect]
        m, lo, hi = _boot(d)
        print(f"Paired, detectable cases: careful git bisect (5 runs/step) minus Perfhound runs = {m:.1f} "
              f"[95 % CI {lo:.1f}, {hi:.1f}].\n")
    print("## Per case (correct share / mean runs)\n")
    print("| case | culprit ratio | group | " + " | ".join(methods) + " |")
    print("|---|---|---|" + "---|" * len(methods))
    for c in cases:
        g = "small" if c in small else "big" if c in big else "no change"
        cells = []
        for m in methods:
            rs = by[(c, m)]
            cells.append(f"{statistics.mean(B(r['correct']) for r in rs):.2f} / {statistics.mean(float(r['runs']) for r in rs):.1f}")
        print(f"| {c.split(':')[-1]} | {ratio[c]:.3f} | {g} | " + " | ".join(cells) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
