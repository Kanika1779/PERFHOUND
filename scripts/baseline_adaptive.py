"""Item 8 / B4: a STRONGER git-bisect baseline - what a careful engineer would do without Perfhound's machinery.

adaptive bisect: git bisect with hard verdicts; at each step the tested commit is run at least 3 times, then again
until the 95 % t-interval of its mean log time lies entirely on one side of the midpoint between the good and bad
levels (from the shared calibration), at most --cap runs; at the cap the nearer level wins. No prior, no queue,
no final check. Compared with git bisect (1 run), careful git bisect (5 runs) and Perfhound, with and without added
log-noise (same NoisySource / bootstrap as replay_experiments.py).

    python scripts/find_truth.py results/windows --out results/windows_swe_truth     # SWE clear windows (14)
    python scripts/baseline_adaptive.py --out results/baseline_adaptive_v1.md
"""
from __future__ import annotations

import argparse
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_experiments import NoisySource, boot, load  # noqa: E402

from perfhound.search import FixedTester, SPRTTester, localize  # noqa: E402
from perfhound.search.sprt import Verdict  # noqa: E402

T975 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262, 11: 2.228,
        12: 2.201, 13: 2.179, 14: 2.160, 15: 2.145, 16: 2.131, 17: 2.120, 18: 2.110, 19: 2.101, 20: 2.093}
GIT_BISECT = dict(strategy="bisect", confirm=False, anchor=False)
DATASETS = {
    "swe (14 clear)": ("results/windows_swe_truth", "results/priors.jsonl"),
    "pandas n20 (6 clear)": ("results/windows_pandas_truth", "results/priors_pandas_bm25.jsonl"),
    "pandas n100 (5 clear)": ("results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl"),
}


class AdaptiveTester:
    def __init__(self, cap: int = 10, min_runs: int = 3) -> None:
        self.cap, self.min_runs, self.name = cap, min_runs, f"adaptive{cap}"

    def run(self, source, commit, levels) -> Verdict:
        mid = (levels.good + levels.bad) / 2
        ys = []
        while True:
            ys.append(math.log(source.draw(commit)))
            n = len(ys)
            if n < self.min_runs:
                continue
            m, sd = st.mean(ys), st.stdev(ys)
            half = T975[min(n, 20)] * sd / math.sqrt(n)
            if m - half > mid or m + half < mid or n >= self.cap:
                bad_is_up = levels.bad > levels.good
                label = "bad" if (m > mid) == bad_is_up else "good"
                return Verdict(commit, label, n, 0.0, n >= self.cap)


def run(w, method, rep, sigma, cap):
    src = NoisySource(w["samples"], seed=f"{w['case_id']}:{rep}", sigma=sigma)
    c = w["commits"]
    if method == "git bisect":
        r = localize(src, c, None, tester=FixedTester(1), update="hard", **GIT_BISECT)
    elif method == "careful (5/step)":
        r = localize(src, c, None, tester=FixedTester(5), update="hard", **GIT_BISECT)
    elif method == "adaptive bisect":
        r = localize(src, c, None, tester=AdaptiveTester(cap), update="hard", **GIT_BISECT)
    else:
        r = localize(src, c, w["prior"], tester=SPRTTester(), update="soft", strategy="hybrid")
    k = w["culprit_index"]
    return r.index == k, r.index != k and r.stopped == "confident", r.runs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    ap.add_argument("--cap", type=int, default=10)
    ap.add_argument("--sigmas", type=float, nargs="*", default=[0, 0.05, 0.10])
    a = ap.parse_args()
    L = [f"# Stronger baseline: adaptive git bisect (cap {a.cap} runs/step), {a.repeats} replays", "",
         "| dataset | added sigma | method | correct % | wrong+confident % [95 % CI] | mean runs |", "|---|---|---|---|---|---|"]
    for name, (wd, pr) in DATASETS.items():
        ws = load(wd, pr)
        for s in a.sigmas:
            for m in ("git bisect", "careful (5/step)", "adaptive bisect", "perfhound"):
                per = []
                for w in ws:
                    rs = [run(w, m, i, s, a.cap) for i in range(a.repeats)]
                    per.append((st.mean(r[0] for r in rs), 100 * st.mean(r[1] for r in rs), st.mean(r[2] for r in rs)))
                fl = boot([p[1] for p in per])
                L.append(f"| {name} | {s} | {m} | {100 * st.mean(p[0] for p in per):.1f} | "
                         f"{fl[0]:.1f} [{fl[1]:.1f}, {fl[2]:.1f}] | {st.mean(p[2] for p in per):.1f} |")
                print(L[-1], flush=True)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
