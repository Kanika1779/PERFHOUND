"""B11 / EV-013 - ablation: full Perfhound with ONE component removed at a time (replay only, no new runs).

    python scripts/ablation.py --out results/ablation_v1

Variants (everything else = the current default, strategy "hybrid"):
  full          Perfhound default
  -llm          prior = retrieval only (RAG kept, LLM rescoring removed)
  -prior        uniform prior (no RAG, no LLM) - the queue then has nothing to rank by
  -queue        bisection only, LLM prior kept (= pba_llm)
  -cost_switch  fixed top-5 queue instead of the expected-cost switch (QueueCost)
  -reuse        queue evidence not reused by bisection
  -sprt         SPRT replaced by a fixed 5 runs per test (soft updates kept)
  -auto_error   test error rate fixed at 0.05 instead of learned
  -anchor       no good/bad re-measurement before each test (drift guard)
  -confirm      no final paired parent-vs-culprit check
  -soft         hard bisection updates (a verdict eliminates half) instead of soft, error-tolerant ones
  -stats        ALL statistics removed at once: 1 run per test, hard updates, no confirm, no anchor (queue + prior kept)
NOT ablated: the execution trace - eval_prioritizer.py never used it, so no reported number depends on it.

Datasets: SWE-fficiency 23 windows (split detectable / no-change by the same rule as analyze_search.py) and the
6 clear pandas regressions (n20). pandas is also run with added log-noise sigma 0.10 (same NoisySource as
replay_experiments.py, same caveat: replay reuse flatters many-run variants).
Differences are PAIRED with full (same case, same replay seeds), CI = case-level cluster bootstrap.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_experiments import NoisySource, boot, load  # noqa: E402

from perfhound.search import FixedTester, SPRTTester, localize  # noqa: E402

VARIANTS = {
    "full": dict(),
    "-llm": dict(prior="retrieval"),
    "-prior": dict(prior=None),
    "-queue": dict(strategy="bisect"),
    "-cost_switch": dict(switching="fixed"),
    "-reuse": dict(reuse_queue=False),
    "-sprt": dict(tester="fixed5"),
    "-auto_error": dict(error=0.05),
    "-anchor": dict(anchor=False),
    "-confirm": dict(confirm=False),
    "-soft": dict(update="hard"),
    "-stats": dict(update="hard", tester="fixed1", confirm=False, anchor=False),
}


def load_with_retrieval(windows, priors):
    ws = load(windows, priors)
    pr = {}
    for l in Path(priors).read_text(encoding="utf-8").splitlines():
        if l.strip():
            r = json.loads(l)
            pr[r["case_id"]] = r
    for w in ws:
        p = pr.get(w["case_id"])
        w["retrieval"] = p["retrieval"] if p and p["candidates"] == w["commits"][1:] else None
    return [w for w in ws if w["prior"] is not None]


def run(w, variant, rep, sigma):
    cfg = dict(VARIANTS[variant])
    src = NoisySource(w["samples"], seed=f"{w['case_id']}:{rep}", sigma=sigma)
    which = cfg.pop("prior", "llm")
    prior = {"llm": w["prior"], "retrieval": w["retrieval"], None: None}[which]
    t = cfg.pop("tester", None)
    tester = FixedTester(5) if t == "fixed5" else FixedTester(1) if t == "fixed1" else SPRTTester()
    update = cfg.pop("update", "soft")
    r = localize(src, w["commits"], prior, tester=tester, update=update, **{"strategy": "hybrid", **cfg})
    k = w["culprit_index"]
    return {"correct": float(r.index == k), "false_loc": float(r.index != k and r.stopped == "confident"),
            "no_change": float(r.stopped == "no_change"),
            "unresolved": float(r.stopped in ("uncertain", "budget")), "runs": float(r.runs),
            "reused": float(src.reused)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sets = []
    swe = load_with_retrieval("results/windows", "results/priors.jsonl")
    pandas = load_with_retrieval("results/windows_pandas_truth", "results/priors_pandas.jsonl")
    per = {}  # (dataset, sigma, case, variant) -> mean dict
    for name, ws, sigma in (("swe", swe, 0.0), ("pandas", pandas, 0.0), ("pandas", pandas, 0.10)):
        for w in ws:
            for v in VARIANTS:
                rows = [run(w, v, rep, sigma) for rep in range(args.repeats)]
                per[(name, sigma, w["case_id"], v)] = {k: st.mean(r[k] for r in rows) for k in rows[0]}
            print(f"  {name} sigma={sigma} {w['case_id']}: done", flush=True)
        sets.append((name, ws, sigma))
    with open(out / "per_case.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dataset", "sigma", "case_id", "variant", "correct", "false_loc", "no_change", "unresolved",
                     "runs", "reused"])
        for (d, s, c, v), m in per.items():
            wr.writerow([d, s, c, v] + [round(m[k], 4) for k in
                                        ("correct", "false_loc", "no_change", "unresolved", "runs", "reused")])
    L = ["# Ablation (B11 / EV-013) - full Perfhound minus one component", "",
         f"Replay, {args.repeats} replays per case and variant, stat = mean, priors: SWE results/priors.jsonl, "
         "pandas results/priors_pandas.jsonl (hybrid retrieval). Delta = variant - full, paired, "
         "95 % case-level cluster bootstrap. Positive delta runs = the component SAVES runs.", "",
         "Execution trace not ablated: no reported ranking used it.", ""]
    for name, ws, sigma in sets:
        groups = [("all 6 clear", [w["case_id"] for w in ws])] if name == "pandas" else []
        if name == "swe":
            det = [w["case_id"] for w in ws if per[(name, sigma, w["case_id"], "full")]["no_change"] < 0.5]
            groups = [(f"detectable ({len(det)})", det),
                      (f"no change ({len(ws) - len(det)})", [w["case_id"] for w in ws if w["case_id"] not in det])]
        for gname, cases in groups:
            L += [f"## {name}, added noise sigma {sigma}, {gname}", "",
                  "| variant | correct % | wrong+confident % | unresolved % | no-change % | mean runs | "
                  "delta runs vs full [95 % CI] | delta wrong+conf pts [95 % CI] | reuse % |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for v in VARIANTS:
                ms = [per[(name, sigma, c, v)] for c in cases]
                fs = [per[(name, sigma, c, "full")] for c in cases]
                mean = {k: st.mean(m[k] for m in ms) for k in ms[0]}
                dr = boot([m["runs"] - f["runs"] for m, f in zip(ms, fs)])
                df = boot([100 * (m["false_loc"] - f["false_loc"]) for m, f in zip(ms, fs)])
                reuse = 100 * sum(m["reused"] for m in ms) / max(1e-9, sum(m["runs"] for m in ms))
                dcell = "-" if v == "full" else f"{dr[0]:+.1f} [{dr[1]:+.1f}, {dr[2]:+.1f}]"
                fcell = "-" if v == "full" else f"{df[0]:+.1f} [{df[1]:+.1f}, {df[2]:+.1f}]"
                L.append(f"| {v} | {100*mean['correct']:.1f} | {100*mean['false_loc']:.1f} | "
                         f"{100*mean['unresolved']:.1f} | {100*mean['no_change']:.1f} | {mean['runs']:.1f} | "
                         f"{dcell} | {fcell} | {reuse:.0f} |")
            L.append("")
    (out / "ablation.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
