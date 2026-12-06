"""What does the final paired check buy? (replay only)

    python scripts/final_check_tradeoff.py --out results/paper_v2/final_check.md

For Perfhound with and without the final check: correct / wrong-and-confident / unresolved / no-change rates and
runs, per window set and noise level. For the full method, every final check is classified against the measured
culprit: a REJECT of a wrong commit = an error caught; a REJECT of the right commit = a false alarm of the check
(costs runs, may end in "uncertain"); an ACCEPT of a wrong commit = an error the check missed.
Also verifies the two "all safeguards removed" ablation rows: they differ only in runs per test (1 vs median of 5).
"""
from __future__ import annotations

import argparse
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ablation  # noqa: E402
from replay_experiments import NoisySource, load  # noqa: E402

from perfhound.search import FixedTester, SPRTTester, localize  # noqa: E402

SETS = {"SWE-fficiency (14)": ("results/windows_swe_truth", "results/priors.jsonl"),
        "pandas 20 (6)": ("results/windows_pandas_truth", "results/priors_pandas_bm25.jsonl"),
        "pandas 100 (5)": ("results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    a = ap.parse_args()
    L = ["# Final paired check: trade-off (scripts/final_check_tradeoff.py)", "",
         "| set | sigma | variant | correct | wrong+conf | unresolved | no change | mean runs | checks: caught wrong / "
         "rejected right / missed wrong / accepted right |", "|---|---|---|---|---|---|---|---|---|"]
    for name, (wd, pr) in SETS.items():
        ws = load(wd, pr)
        for s in (0.0, 0.05, 0.10):
            for confirm in (True, False):
                n = 0
                out = dict(correct=0, wrong=0, unres=0, nochg=0, runs=0.0)
                ck = dict(caught=0, falsrej=0, missed=0, ok=0)
                for w in ws:
                    k = w["culprit_index"]
                    for i in range(a.repeats):
                        src = NoisySource(w["samples"], seed=f"{w['case_id']}:{i}", sigma=s)
                        r = localize(src, w["commits"], w["prior"], tester=SPRTTester(), update="soft",
                                     strategy="hybrid", confirm=confirm)
                        n += 1
                        out["correct"] += r.index == k
                        out["wrong"] += r.index != k and r.stopped == "confident"
                        out["unres"] += r.stopped in ("uncertain", "budget")
                        out["nochg"] += r.stopped == "no_change"
                        out["runs"] += r.runs
                        for c in r.confirmations:
                            if getattr(c, "phase", "") != "check":
                                continue
                            right = c.commit == w["commits"][k]
                            if c.confirmed:
                                ck["ok" if right else "missed"] += 1
                            else:
                                ck["falsrej" if right else "caught"] += 1
                pct = lambda x: f"{x}/{n} ({100 * x / n:.1f} %)"
                chk = (f"{ck['caught']} / {ck['falsrej']} / {ck['missed']} / {ck['ok']}" if confirm else "--")
                L.append(f"| {name} | {s} | {'full' if confirm else 'no final check'} | {pct(out['correct'])} | "
                         f"{pct(out['wrong'])} | {pct(out['unres'])} | {pct(out['nochg'])} | {out['runs'] / n:.1f} | {chk} |")
                print(L[-1], flush=True)
    # verify the two all-removed rows
    L += ["", "## The two 'all safeguards removed' rows", ""]
    base = dict(update="hard", confirm=False, anchor=False, error=0.05)
    for wd, pr, s, nm in (("results/windows_pandas_truth", "results/priors_pandas_bm25.jsonl", 0.10, "pandas 20, 0.10"),
                          ("results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl", 0.05, "pandas 100, 0.05")):
        ws = ablation.load_with_retrieval(wd, pr)
        for t, lab in (("fixed1", "1 run per test (Table III, -stats)"), ("fixed5", "median of 5 runs per test (Table IV)")):
            ablation.VARIANTS["_chk"] = {**base, "tester": t}
            rs = [ablation.run(w, "_chk", i, s) for w in ws for i in range(a.repeats)]
            L.append(f"- {nm}, {lab}: wrong+conf {int(sum(r['false_loc'] for r in rs))}/{len(rs)} "
                     f"({100 * st.mean(r['false_loc'] for r in rs):.1f} %), runs {st.mean(r['runs'] for r in rs):.1f}")
            print(L[-1], flush=True)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
