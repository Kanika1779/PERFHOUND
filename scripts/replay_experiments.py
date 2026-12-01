"""Replay-only robustness experiments on the recorded windows (no new benchmark runs).

    python scripts/replay_experiments.py heldout --out results/heldout_v1
    python scripts/replay_experiments.py noise   --out results/noise_v1

heldout  The queue settings (queue_beta 0.2, bisect_factor 3.5) were chosen while looking at the simulation and the
         SWE-fficiency replays. This tests them on cases they were not chosen on:
           (a) grid over queue_beta x bisect_factor on every dataset (sensitivity surface);
           (b) leave-one-case-out on SWE-fficiency: pick the cheapest setting whose wrong+confident rate on the
               OTHER detectable cases is <= --max-false, score it on the held-out case;
           (c) pandas (recorded 1 Dec, after the policy was fixed on 30 Nov) as an untouched test set:
               settings picked on SWE-fficiency only, scored on pandas.
noise    Adds multiplicative log-normal noise (fresh per draw, seeded) to the recorded samples at controlled levels,
         on top of the machine's own noise, and compares git bisect with Perfhound. Truth is unchanged: noise is
         added to every commit alike. Answers RQ4: where does each method start blaming the wrong commit?

Confidence intervals resample CASES (cluster bootstrap, 10 000 resamples), as in analyze_search.py.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import random
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

from perfhound.search import FixedTester, ReplaySource, SPRTTester, localize

DATASETS = {
    "swe": ("results/windows", "results/priors.jsonl"),
    "pandas": ("results/windows_pandas_truth", "results/priors_pandas.jsonl"),
}
GIT_BISECT = dict(strategy="bisect", confirm=False, anchor=False)


def load(windows: str, priors: str) -> list[dict]:
    pr = {}
    for l in Path(priors).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            pr[r["case_id"]] = r
    out = []
    for p in sorted(Path(windows).glob("*.json")):
        w = json.loads(p.read_text(encoding="utf-8"))
        if not w.get("complete") or "times" not in w:
            continue
        w["samples"] = {c: [st.mean(t) for t in ts] for c, ts in w["times"].items()}
        p_ = pr.get(w["case_id"])
        w["prior"] = p_["llm+retr"] if p_ and p_["candidates"] == w["commits"][1:] else None
        out.append(w)
    return out


class NoisySource(ReplaySource):
    """ReplaySource whose every draw is multiplied by exp(sigma * z), z ~ N(0, 1), independently per draw."""

    def __init__(self, samples, *, seed, sigma: float) -> None:
        super().__init__(samples, seed=seed)
        self._noise = random.Random(f"noise:{seed}")
        self.sigma = sigma

    def draw(self, commit: str) -> float:
        x = super().draw(commit)
        return x * math.exp(self.sigma * self._noise.gauss(0, 1)) if self.sigma else x


def run_one(w, method: str, rep: int, *, sigma: float = 0.0, beta: float = 0.2, factor: float = 3.5) -> dict:
    src = NoisySource(w["samples"], seed=f"{w['case_id']}:{rep}", sigma=sigma)
    c = w["commits"]
    if method == "bisect1":
        r = localize(src, c, None, tester=FixedTester(1), update="hard", **GIT_BISECT)
    elif method == "bisect5":
        r = localize(src, c, None, tester=FixedTester(5), update="hard", **GIT_BISECT)
    elif method == "pba_uniform":
        r = localize(src, c, None, tester=SPRTTester(), update="soft", strategy="bisect")
    elif method == "hybrid_2026_10":
        r = localize(src, c, w["prior"], tester=SPRTTester(), update="soft", strategy="hybrid", switching="fixed",
                     queue_beta=0.05, reuse_queue=False)
    elif method == "perfhound":
        r = localize(src, c, w["prior"], tester=SPRTTester(), update="soft", strategy="hybrid",
                     queue_beta=beta, bisect_factor=factor)
    else:
        raise ValueError(method)
    k = w["culprit_index"]
    return {"correct": r.index == k, "false_loc": r.index != k and r.stopped == "confident",
            "no_change": r.stopped == "no_change", "unresolved": r.stopped in ("uncertain", "budget"), "runs": r.runs}


def case_means(w, method, reps, **kw) -> dict:
    rows = [run_one(w, method, rep, **kw) for rep in range(reps)]
    return {k: st.mean(float(r[k]) for r in rows) for k in rows[0]}


def boot(values, n=10000, seed=1):
    if not values:
        return float("nan"), float("nan"), float("nan")
    rng = random.Random(seed)
    m = sorted(st.mean(rng.choice(values) for _ in values) for _ in range(n))
    return st.mean(values), m[int(0.025 * n)], m[int(0.975 * n) - 1]


def fmt(t, pct=False):
    s = 100 if pct else 1
    return f"{t[0]*s:.1f} [{t[1]*s:.1f}, {t[2]*s:.1f}]"


def detectable(w, reps) -> bool:
    """Same rule as analyze_search.py: the default policy finds a change in >= half of the replays."""
    return case_means(w, "perfhound", reps)["no_change"] < 0.5


# ----------------------------------------------------------------------------------------------------------- heldout
def heldout(args) -> int:
    betas = [0.05, 0.1, 0.2, 0.3]
    factors = [2.0, 2.5, 3.5, 5.0]
    grid = list(itertools.product(betas, factors))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = {d: [w for w in load(*DATASETS[d]) if w["prior"] is not None] for d in DATASETS}
    # per case, per setting: case-level means
    res = {}
    for d, ws in data.items():
        for w in ws:
            w["detect"] = detectable(w, args.repeats)
            for b, f in grid:
                res[(w["case_id"], b, f)] = case_means(w, "perfhound", args.repeats, beta=b, factor=f)
            res[(w["case_id"], "oct")] = case_means(w, "hybrid_2026_10", args.repeats)
            print(f"  {d} {w['case_id']}: done", flush=True)
    with open(out / "grid.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dataset", "case_id", "detectable", "queue_beta", "bisect_factor", "correct", "false_loc", "no_change", "runs"])
        for d, ws in data.items():
            for w in ws:
                for b, f in grid:
                    r = res[(w["case_id"], b, f)]
                    wr.writerow([d, w["case_id"], w["detect"], b, f, r["correct"], r["false_loc"], r["no_change"], r["runs"]])

    def score(cases, key):
        det = [c for c in cases if c["detect"]]
        non = [c for c in cases if not c["detect"]]
        return {"runs": st.mean(res[(c["case_id"],) + key]["runs"] for c in det) if det else float("nan"),
                "false_loc": st.mean(res[(c["case_id"],) + key]["false_loc"] for c in det) if det else 0.0,
                "false_alarm": st.mean(res[(c["case_id"],) + key]["false_loc"] for c in non) if non else 0.0}

    def pick(cases):
        ok = [(score(cases, g)["runs"], g) for g in grid
              if score(cases, g)["false_loc"] <= args.max_false and score(cases, g)["false_alarm"] <= args.max_alarm]
        return min(ok)[1] if ok else (0.05, 3.5)

    L = ["# Held-out test of the queue settings\n",
         f"Replay only, {args.repeats} replays per case and setting. Rule for picking a setting: cheapest mean runs on "
         f"detectable cases with wrong+confident <= {args.max_false:.3f} and false alarm (wrong + confident) on no-change cases <= "
         f"{args.max_alarm:.3f}. Current default: queue_beta 0.2, bisect_factor 3.5.\n"]
    for d, ws in data.items():
        L.append(f"## Sensitivity surface — {d} ({sum(w['detect'] for w in ws)} detectable, "
                 f"{sum(not w['detect'] for w in ws)} no-change cases)\n")
        L.append("mean runs on detectable cases / wrong+confident % / false alarm % on no-change cases\n")
        L.append("| queue_beta \\ bisect_factor | " + " | ".join(str(f) for f in factors) + " |")
        L.append("|---|" + "---|" * len(factors))
        for b in betas:
            cells = []
            for f in factors:
                s = score(ws, (b, f))
                mark = " **(default)**" if (b, f) == (0.2, 3.5) else ""
                cells.append(f"{s['runs']:.1f} / {100*s['false_loc']:.1f} / {100*s['false_alarm']:.1f}{mark}")
            L.append(f"| {b} | " + " | ".join(cells) + " |")
        so = score(ws, ("oct",))
        L.append(f"\nOctober policy: {so['runs']:.1f} / {100*so['false_loc']:.1f} / {100*so['false_alarm']:.1f}\n")

    # (b) leave-one-case-out on SWE
    swe = data["swe"]
    chosen, loo_new, loo_def, loo_oct = [], [], [], []
    for i, w in enumerate(swe):
        rest = swe[:i] + swe[i + 1:]
        g = pick(rest)
        chosen.append(g)
        if w["detect"]:
            loo_new.append(res[(w["case_id"],) + g]["runs"])
            loo_def.append(res[(w["case_id"], 0.2, 3.5)]["runs"])
            loo_oct.append(res[(w["case_id"], "oct")]["runs"])
    cnt = defaultdict(int)
    for g in chosen:
        cnt[g] += 1
    sel = pick(swe)
    L.append("## Leave-one-case-out on SWE-fficiency\n")
    L.append(f"Setting picked on all SWE cases: queue_beta {sel[0]}, bisect_factor {sel[1]}. "
             f"Picked per fold: " + ", ".join(f"{g} x{k}" for g, k in sorted(cnt.items())) + ".\n")
    diff_tuned = [o - n for o, n in zip(loo_oct, loo_new)]
    diff_def = [o - n for o, n in zip(loo_oct, loo_def)]
    L.append("| quantity (detectable SWE cases) | estimate [95 % CI] |")
    L.append("|---|---|")
    L.append(f"| runs, October policy | {fmt(boot(loo_oct))} |")
    L.append(f"| runs, default (0.2, 3.5), in-sample | {fmt(boot(loo_def))} |")
    L.append(f"| runs, setting re-picked without the scored case (held-out) | {fmt(boot(loo_new))} |")
    L.append(f"| runs saved vs October, default in-sample | {fmt(boot(diff_def))} |")
    L.append(f"| runs saved vs October, held-out | {fmt(boot(diff_tuned))} |")
    L.append("")

    # (c) pandas as untouched test set
    pd_ = data["pandas"]
    det = [w for w in pd_ if w["detect"]]
    L.append("## pandas as an untouched test set\n")
    L.append("pandas was recorded after the policy was fixed, so the default was never tuned on it.\n")
    L.append("| policy | runs [95 % CI] | wrong + confident % |")
    L.append("|---|---|---|")
    for name, key in (("October", ("oct",)), ("default (0.2, 3.5)", (0.2, 3.5)), (f"picked on SWE {sel}", sel)):
        L.append(f"| {name} | {fmt(boot([res[(w['case_id'],) + key]['runs'] for w in det]))} | "
                 f"{100*st.mean(res[(w['case_id'],) + key]['false_loc'] for w in det):.1f} |")
    d = [res[(w['case_id'], 'oct')]['runs'] - res[(w['case_id'], 0.2, 3.5)]['runs'] for w in det]
    L.append(f"\nruns saved vs October on pandas (default): {fmt(boot(d))}\n")
    (out / "heldout.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


# ------------------------------------------------------------------------------------------------------------- noise
def noise(args) -> int:
    sigmas = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
    methods = ["bisect1", "bisect5", "pba_uniform", "hybrid_2026_10", "perfhound"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, L = [], ["# Noise-injection replay\n",
                   f"Recorded samples x exp(sigma * z), fresh z per draw; {args.repeats} replays per case, method and "
                   "level. Only cases with a detectable change on the clean recording. Intervals resample cases.\n"]
    for d in DATASETS:
        ws = [w for w in load(*DATASETS[d]) if w["prior"] is not None]
        ws = [w for w in ws if detectable(w, args.repeats)]
        # the machine's own noise: pooled sd of log samples within a commit
        own = []
        for w in ws:
            for v in w["samples"].values():
                if len(v) > 1:
                    lv = [math.log(x) for x in v]
                    own.append(st.stdev(lv))
        per = defaultdict(dict)
        for s in sigmas:
            for m in methods:
                for w in ws:
                    cm = case_means(w, m, args.repeats, sigma=s)
                    per[(s, m)][w["case_id"]] = cm
                    rows.append({"dataset": d, "sigma": s, "method": m, "case_id": w["case_id"], **cm})
            print(f"  {d} sigma {s}: done", flush=True)
        L.append(f"## {d} — {len(ws)} detectable cases, machine's own noise: median sd(log) = {st.median(own):.3f}\n")
        L.append("wrong + confident % [95 % CI] / mean runs\n")
        L.append("| added sigma | " + " | ".join(methods) + " |")
        L.append("|---|" + "---|" * len(methods))
        for s in sigmas:
            cells = []
            for m in methods:
                v = per[(s, m)]
                fl = boot([v[w["case_id"]]["false_loc"] for w in ws])
                cells.append(f"{fmt(fl, pct=True)} / {st.mean(v[w['case_id']]['runs'] for w in ws):.1f}")
            L.append(f"| {s:.2f} | " + " | ".join(cells) + " |")
        L.append("\ncorrect % per level\n")
        L.append("| added sigma | " + " | ".join(methods) + " |")
        L.append("|---|" + "---|" * len(methods))
        for s in sigmas:
            L.append(f"| {s:.2f} | " + " | ".join(
                f"{100*st.mean(per[(s, m)][w['case_id']]['correct'] for w in ws):.1f}" for m in methods) + " |")
        L.append("\npaired difference in wrong+confident, git bisect minus Perfhound (points, case-level CI)\n")
        L.append("| added sigma | bisect1 - perfhound | bisect5 - perfhound |")
        L.append("|---|---|---|")
        for s in sigmas:
            dd = lambda a: [per[(s, a)][w["case_id"]]["false_loc"] - per[(s, "perfhound")][w["case_id"]]["false_loc"] for w in ws]
            L.append(f"| {s:.2f} | {fmt(boot(dd('bisect1')), pct=True)} | {fmt(boot(dd('bisect5')), pct=True)} |")
        L.append("")
    with open(out / "noise.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    (out / "noise.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=["heldout", "noise"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    ap.add_argument("--max-false", type=float, default=0.01, help="heldout: max wrong+confident rate when picking")
    ap.add_argument("--max-alarm", type=float, default=0.05, help="heldout: max false-alarm rate when picking")
    args = ap.parse_args()
    return heldout(args) if args.experiment == "heldout" else noise(args)


if __name__ == "__main__":
    sys.exit(main())
