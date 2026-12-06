"""Every number, table and figure of the paper (paper/perfhound_v2.tex), regenerated from committed recordings.

    python scripts/find_truth.py results/windows --out results/windows_swe_truth     # once: SWE clear windows
    python scripts/paper_numbers.py --out results/paper_v2

Replay only (no benchmark runs). Datasets (clear windows, measured ground truth by scripts/find_truth.py):
  swe   results/windows_swe_truth        priors results/priors.jsonl           (hybrid BM25 + dense retrieval)
  p20   results/windows_pandas_truth     priors results/priors_pandas_bm25.jsonl
  p100  results/windows_pandas100_truth  priors results/priors_pandas100_bm25.jsonl
Methods: git bisect (1 run/step), careful git bisect (median of 5), adaptive git bisect (t-interval, cap 10),
Perfhound without prior (uniform), Perfhound. Noise: samples x exp(sigma z), fresh z per draw.
CIs: 95 % case-level cluster bootstrap (10 000 resamples). Writes summary.md, numbers.json, noise.csv, fig_noise.pdf,
ablation.md, nochange.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ablation import VARIANTS, load_with_retrieval  # noqa: E402
from ablation import run as ablation_run  # noqa: E402
from baseline_adaptive import AdaptiveTester  # noqa: E402
from find_truth import analyse  # noqa: E402
from replay_experiments import NoisySource, boot, load  # noqa: E402

from perfhound.search import FixedTester, SPRTTester, localize  # noqa: E402

DATA = {
    "swe": ("results/windows_swe_truth", "results/priors.jsonl", "SWE-fficiency (14)"),
    "p20": ("results/windows_pandas_truth", "results/priors_pandas_bm25.jsonl", "pandas, 20 commits (6)"),
    "p100": ("results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl", "pandas, 100 commits (5)"),
}
METHODS = ["git bisect", "careful git bisect", "adaptive git bisect", "Perfhound, no prior", "Perfhound"]
SIGMAS = [0.0, 0.05, 0.10, 0.15, 0.20]
GIT = dict(strategy="bisect", confirm=False, anchor=False)


def run(w, m, rep, sigma):
    src = NoisySource(w["samples"], seed=f"{w['case_id']}:{rep}", sigma=sigma)
    c = w["commits"]
    if m == "git bisect":
        r = localize(src, c, None, tester=FixedTester(1), update="hard", **GIT)
    elif m == "careful git bisect":
        r = localize(src, c, None, tester=FixedTester(5), update="hard", **GIT)
    elif m == "adaptive git bisect":
        r = localize(src, c, None, tester=AdaptiveTester(10), update="hard", **GIT)
    elif m == "Perfhound, no prior":
        r = localize(src, c, None, tester=SPRTTester(), update="soft", strategy="hybrid")
    else:
        r = localize(src, c, w["prior"], tester=SPRTTester(), update="soft", strategy="hybrid")
    k = w.get("culprit_index")
    return {"correct": float(r.index == k), "wrong_conf": float(r.index != k and r.stopped == "confident"),
            "confident": float(r.stopped == "confident"), "unresolved": float(r.stopped in ("uncertain", "budget")),
            "no_change": float(r.stopped == "no_change"), "runs": float(r.runs), "reused": float(src.reused)}


def case_mean(w, m, sigma, reps):
    rows = [run(w, m, i, sigma) for i in range(reps)]
    return {k: st.mean(r[k] for r in rows) for k in rows[0]}


def machine_noise(ws):
    """Median over commits of the sd of log sample values (the recording machine's own noise)."""
    sds = [st.stdev([math.log(v) for v in s]) for w in ws for s in w["samples"].values() if len(s) >= 3]
    return st.median(sds)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/paper_v2")
    ap.add_argument("--repeats", type=int, default=50)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    N = {}
    ws = {d: load(p[0], p[1]) for d, p in DATA.items()}
    N["cases"] = {d: len(v) for d, v in ws.items()}
    N["machine_noise"] = {d: round(machine_noise(v), 4) for d, v in ws.items()}
    N["samples_per_commit"] = {d: st.median(len(s) for w in v for s in w["samples"].values()) for d, v in ws.items()}

    # ---- main comparison + noise sweep
    per = {}
    for d, w_ in ws.items():
        for s in SIGMAS:
            for m in METHODS:
                for w in w_:
                    per[(d, s, m, w["case_id"])] = case_mean(w, m, s, a.repeats)
            print(f"  {d} sigma {s}: done", flush=True)
    with open(out / "noise.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dataset", "sigma", "method", "case_id", "correct", "wrong_conf", "unresolved", "no_change", "runs",
                     "reused"])
        for (d, s, m, c), v in per.items():
            wr.writerow([d, s, m, c] + [round(v[k], 4) for k in ("correct", "wrong_conf", "unresolved", "no_change",
                                                                   "runs", "reused")])

    def agg(d, s, m):
        cs = [w["case_id"] for w in ws[d]]
        v = [per[(d, s, m, c)] for c in cs]
        return {"correct": 100 * st.mean(x["correct"] for x in v),
                "wrong_conf": [100 * x for x in boot([x["wrong_conf"] for x in v])],
                "unresolved": 100 * st.mean(x["unresolved"] for x in v),
                "no_change": 100 * st.mean(x["no_change"] for x in v),
                "runs": list(boot([x["runs"] for x in v])),
                "reuse": 100 * sum(x["reused"] for x in v) / max(1e-9, sum(x["runs"] for x in v))}

    def paired(d, s, m1, m2, key):
        cs = [w["case_id"] for w in ws[d]]
        f = 100 if key == "wrong_conf" else 1
        return list(boot([f * (per[(d, s, m1, c)][key] - per[(d, s, m2, c)][key]) for c in cs]))

    N["table"] = {d: {str(s): {m: agg(d, s, m) for m in METHODS} for s in SIGMAS} for d in ws}
    N["paired"] = {}
    for d in ws:
        for s in SIGMAS:
            for other in ("git bisect", "careful git bisect", "adaptive git bisect"):
                N["paired"][f"{d}|{s}|runs|Perfhound-{other}"] = paired(d, s, "Perfhound", other, "runs")
                N["paired"][f"{d}|{s}|wrong|{other}-Perfhound"] = paired(d, s, other, "Perfhound", "wrong_conf")
            N["paired"][f"{d}|{s}|runs|noprior-Perfhound"] = paired(d, s, "Perfhound, no prior", "Perfhound", "runs")

    # per-case runs at sigma 0 for p100 (ranking hit vs miss)
    pr100 = {}
    for l in Path(DATA["p100"][1]).read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        pr100[r["case_id"]] = r
    N["p100_cases"] = []
    for w in ws["p100"]:
        p = pr100[w["case_id"]]["retrieval"]
        k = w["culprit_index"]
        rank = 1 + sum(x > p[k - 1] for x in p)
        N["p100_cases"].append({"case": w["case_id"].split(":")[-1].split("__")[0], "rank": rank,
                                "perfhound": per[("p100", 0.0, "Perfhound", w["case_id"])]["runs"],
                                "git": per[("p100", 0.0, "git bisect", w["case_id"])]["runs"]})

    # ---- figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 7, "font.family": "serif", "axes.linewidth": 0.5})
    style = {"git bisect": ("#c0392b", "o", "-"), "careful git bisect": ("#e67e22", "s", "-"),
             "adaptive git bisect": ("#8e6c00", "^", "-"), "Perfhound, no prior": ("#2471a3", "D", "--"),
             "Perfhound": ("#1a5276", "D", "-")}
    fig, ax = plt.subplots(2, 3, figsize=(7.16, 3.3), sharex=True)
    for j, d in enumerate(ws):
        for m in METHODS:
            col, mk, ls = style[m]
            y = [N["table"][d][str(s)][m]["wrong_conf"][0] for s in SIGMAS]
            lo = [N["table"][d][str(s)][m]["wrong_conf"][1] for s in SIGMAS]
            hi = [N["table"][d][str(s)][m]["wrong_conf"][2] for s in SIGMAS]
            ax[0, j].plot(SIGMAS, y, color=col, marker=mk, ls=ls, ms=2.5, lw=0.9, label=m)
            ax[0, j].fill_between(SIGMAS, lo, hi, color=col, alpha=0.08, lw=0)
            ax[1, j].plot(SIGMAS, [N["table"][d][str(s)][m]["runs"][0] for s in SIGMAS], color=col, marker=mk,
                          ls=ls, ms=2.5, lw=0.9)
        ax[0, j].set_title(DATA[d][2], fontsize=7)
        ax[1, j].set_yscale("log")
        ax[1, j].set_yticks([15, 25, 50, 100, 200])
        ax[1, j].get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax[1, j].get_yaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax[1, j].set_ylim(12, 260)
        ax[1, j].set_xlabel("added noise (sd of log run time)")
        for r in (0, 1):
            ax[r, j].axvline(N["machine_noise"][d], color="grey", lw=0.6, ls=":")
            ax[r, j].grid(alpha=0.25, lw=0.4)
    ax[0, 0].set_ylabel("wrong + confident (%)")
    ax[1, 0].set_ylabel("benchmark runs (mean)")
    ax[0, 0].legend(fontsize=5.5, frameon=False, loc="upper left")
    fig.tight_layout(pad=0.3)
    fig.savefig(out / "fig_noise.pdf")

    # ---- ablation (same priors as above)
    abl_w = {d: load_with_retrieval(p[0], p[1]) for d, p in DATA.items()}
    cols = [("swe", 0.0), ("p20", 0.0), ("p100", 0.0), ("p20", 0.10), ("p100", 0.05)]
    A = {}
    for d, s in cols:
        for v in VARIANTS:
            rows = []
            for w in abl_w[d]:
                rs = [ablation_run(w, v, i, s) for i in range(a.repeats)]
                rows.append({k: st.mean(r[k] for r in rs) for k in rs[0]})
            A[(d, s, v)] = rows
        print(f"  ablation {d} {s}: done", flush=True)
    N["ablation"] = {}
    for d, s in cols:
        full = A[(d, s, "full")]
        for v in VARIANTS:
            rows = A[(d, s, v)]
            N["ablation"][f"{d}|{s}|{v}"] = {
                "runs": st.mean(r["runs"] for r in rows),
                "wrong_conf": 100 * st.mean(r["false_loc"] for r in rows),
                "d_runs": list(boot([r["runs"] - f["runs"] for r, f in zip(rows, full)])),
                "d_wrong": list(boot([100 * (r["false_loc"] - f["false_loc"]) for r, f in zip(rows, full)]))}

    # ---- windows with no change / weak (SWE, measured verdicts on the full recording set)
    allw = []
    for p in sorted(Path("results/windows").glob("*.json")):
        w = json.loads(p.read_text(encoding="utf-8"))
        if w.get("complete") and "times" in w:
            w["samples"] = {c: [st.mean(t) for t in ts] for c, ts in w["times"].items()}
            w["verdict"] = analyse(w)["verdict"]
            w["prior"] = None
            allw.append(w)
    pr = {}
    for l in Path("results/priors.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        pr[r["case_id"]] = r
    for w in allw:
        p = pr.get(w["case_id"])
        w["prior"] = p["llm+retr"] if p and p["candidates"] == w["commits"][1:] else None
    N["swe_verdicts"] = {v: sum(w["verdict"] == v for w in allw) for v in ("clear", "weak", "none")}
    nc = [w for w in allw if w["verdict"] == "none"]
    N["nochange"] = {}
    for m in METHODS:
        rows = [case_mean(w, m, 0.0, a.repeats) for w in nc]
        N["nochange"][m] = {"confident": list(100 * x for x in boot([r["confident"] for r in rows])),
                            "no_change": 100 * st.mean(r["no_change"] for r in rows),
                            "runs": st.mean(r["runs"] for r in rows),
                            "reuse": 100 * sum(r["reused"] for r in rows) / max(1e-9, sum(r["runs"] for r in rows))}

    (out / "numbers.json").write_text(json.dumps(N, indent=1, default=float), encoding="utf-8")
    L = ["# Paper v2 numbers (scripts/paper_numbers.py)", "", f"cases {N['cases']}, machine noise {N['machine_noise']}",
         f"SWE verdicts {N['swe_verdicts']}", ""]
    for d in ws:
        L += [f"## {DATA[d][2]}", "", "| sigma | method | correct % | wrong+conf % [CI] | runs [CI] | reuse % |",
              "|---|---|---|---|---|---|"]
        for s in SIGMAS:
            for m in METHODS:
                t = N["table"][d][str(s)][m]
                L.append(f"| {s} | {m} | {t['correct']:.1f} | {t['wrong_conf'][0]:.1f} [{t['wrong_conf'][1]:.1f}, "
                         f"{t['wrong_conf'][2]:.1f}] | {t['runs'][0]:.1f} [{t['runs'][1]:.1f}, {t['runs'][2]:.1f}] | "
                         f"{t['reuse']:.0f} |")
        L.append("")
    L += ["## paired", ""] + [f"- {k}: {v[0]:.1f} [{v[1]:.1f}, {v[2]:.1f}]" for k, v in N["paired"].items()]
    L += ["", "## p100 per case (sigma 0)", ""] + [str(x) for x in N["p100_cases"]]
    L += ["", "## ablation", ""] + [f"- {k}: runs {v['runs']:.1f} (d {v['d_runs'][0]:+.1f} [{v['d_runs'][1]:+.1f}, "
                                    f"{v['d_runs'][2]:+.1f}]), wrong {v['wrong_conf']:.1f} (d {v['d_wrong'][0]:+.1f} "
                                    f"[{v['d_wrong'][1]:+.1f}, {v['d_wrong'][2]:+.1f}])"
                                    for k, v in N["ablation"].items()]
    L += ["", f"## SWE no-change windows ({len(nc)})", ""] + [
        f"- {m}: confident {v['confident'][0]:.1f} [{v['confident'][1]:.1f}, {v['confident'][2]:.1f}], "
        f"no-change {v['no_change']:.1f}, runs {v['runs']:.1f}, reuse {v['reuse']:.0f}" for m, v in N["nochange"].items()]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
