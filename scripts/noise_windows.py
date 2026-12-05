"""Noise injection on any recorded window set (replay only): git bisect, careful git bisect, Perfhound without prior,
Perfhound. Same NoisySource and case-level bootstrap as replay_experiments.py.

    python scripts/noise_windows.py results/windows_pandas100_truth results/priors_pandas100_bm25.jsonl \
        --out results/noise_pandas100.md
"""
from __future__ import annotations

import argparse
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_experiments import NoisySource, boot, load  # noqa: E402

from perfhound.search import FixedTester, SPRTTester, localize  # noqa: E402

GIT_BISECT = dict(strategy="bisect", confirm=False, anchor=False)


def run(w, m, rep, sigma):
    src = NoisySource(w["samples"], seed=f"{w['case_id']}:{rep}", sigma=sigma)
    c = w["commits"]
    if m == "bisect1":
        r = localize(src, c, None, tester=FixedTester(1), update="hard", **GIT_BISECT)
    elif m == "bisect5":
        r = localize(src, c, None, tester=FixedTester(5), update="hard", **GIT_BISECT)
    elif m == "pba_uniform":
        r = localize(src, c, None, tester=SPRTTester(), update="soft", strategy="bisect")
    else:
        r = localize(src, c, w["prior"], tester=SPRTTester(), update="soft", strategy="hybrid")
    k = w["culprit_index"]
    return r.index == k, r.index != k and r.stopped == "confident", r.runs, src.reused


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("windows")
    ap.add_argument("priors")
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    ap.add_argument("--sigmas", type=float, nargs="*", default=[0, 0.05, 0.10, 0.15])
    a = ap.parse_args()
    ws = load(a.windows, a.priors)
    L = [f"# Noise injection: {a.windows} ({len(ws)} cases), priors {a.priors}, {a.repeats} replays", "",
         "| added sigma | method | correct % | wrong+confident % [95 % CI] | mean runs | reuse % |", "|---|---|---|---|---|---|"]
    for s in a.sigmas:
        for m in ("bisect1", "bisect5", "pba_uniform", "perfhound"):
            per = []
            for w in ws:
                rs = [run(w, m, i, s) for i in range(a.repeats)]
                per.append((st.mean(r[0] for r in rs), 100 * st.mean(r[1] for r in rs), st.mean(r[2] for r in rs),
                            sum(r[3] for r in rs) / max(1, sum(r[2] for r in rs))))
            fl = boot([p[1] for p in per])
            L.append(f"| {s} | {m} | {100 * st.mean(p[0] for p in per):.1f} | {fl[0]:.1f} [{fl[1]:.1f}, {fl[2]:.1f}] | "
                     f"{st.mean(p[2] for p in per):.1f} | {100 * st.mean(p[3] for p in per):.0f} |")
            print(L[-1], flush=True)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
