"""Pairwise ablation of Perfhound's statistical safeguards (replay only): which combinations carry the reliability?

    python scripts/ablation_pairs.py --out results/paper_v2/ablation_pairs.md

Safeguards: sprt (vs 5 runs/test), auto_error (vs e=0.05), anchor, confirm (final paired check), soft (vs hard
updates). All 10 pairs and the all-removed variant, on pandas n20 sigma 0.10 and pandas n100 sigma 0.05, bm25 priors,
50 replays, case-level bootstrap. Reports wrong-and-confident count, rate and runs.
"""
from __future__ import annotations

import argparse
import itertools
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ablation  # noqa: E402
from replay_experiments import boot  # noqa: E402

SAFE = {"sprt": dict(tester="fixed5"), "auto_error": dict(error=0.05), "anchor": dict(anchor=False),
        "confirm": dict(confirm=False), "soft": dict(update="hard")}
SETS = [("pandas n20, sigma 0.10", "results/windows_pandas_truth", "results/priors_pandas_bm25.jsonl", 0.10),
        ("pandas n100, sigma 0.05", "results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl", 0.05)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    a = ap.parse_args()
    variants = {"full": {}}
    for k in SAFE:
        variants[f"-{k}"] = dict(SAFE[k])
    for x, y in itertools.combinations(SAFE, 2):
        variants[f"-{x} -{y}"] = {**SAFE[x], **SAFE[y]}
    variants["-all five"] = {k: v for d in SAFE.values() for k, v in d.items()}
    L = ["# Pairwise ablation of the statistical safeguards (scripts/ablation_pairs.py)", ""]
    for name, wd, pr, s in SETS:
        ws = ablation.load_with_retrieval(wd, pr)
        L += [f"## {name} ({len(ws)} cases x {a.repeats} replays)", "",
              "| removed | wrong+conf (count) | wrong+conf % [95 % CI] | mean runs |", "|---|---|---|---|"]
        for v, cfg in variants.items():
            ablation.VARIANTS[v] = cfg
            per = []
            for w in ws:
                rs = [ablation.run(w, v, i, s) for i in range(a.repeats)]
                per.append((sum(r["false_loc"] for r in rs), st.mean(r["runs"] for r in rs)))
            c = boot([100 * p[0] / a.repeats for p in per])
            L.append(f"| {v} | {int(sum(p[0] for p in per))}/{len(ws) * a.repeats} | {c[0]:.1f} [{c[1]:.1f}, {c[2]:.1f}] | "
                     f"{st.mean(p[1] for p in per):.1f} |")
            print(L[-1], flush=True)
        L.append("")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
