"""Find the commit where a recorded window ACTUALLY changes speed - ground truth by exhaustive measurement.

    python scripts/find_truth.py results/windows_pandas --out results/windows_pandas_truth \
        --report results/windows_pandas_truth/truth.md

Why: a CI-flagged or reported culprit can be wrong (pandas-asv-73: asv-runner flagged a documentation-only commit; the
recording shows the slowdown two commits later, in the commit that changed the skew/kurt code). Every commit of a
recorded window has >= 6 samples (good and bad >= 20), far more than any search strategy uses, so the change point of
the whole recording is a much stronger ground truth than one CI comparison.

Per window (log of every sample):
  * best single change point k: the split of commits [0, k) | [k, n] with the smallest squared error;
  * effect = exp(mean after - mean before); local check = commit k-1 vs commit k (Welch t on their samples);
  * stability = share of 1000 bootstrap re-draws (samples resampled within each commit) that pick the same k;
  * a second change point inside either side, if as large as half the main one, marks the window "multiple".
Verdict: clear   |effect| >= 5 %, stability >= 0.9, local t >= 4, not multiple
         weak    a change, but one of the conditions fails (reported, NOT used as ground truth)
         none    |effect| < 3 % or global t < 3 (nothing to localize on this machine)
Clear windows are written to --out with culprit_index = k; the reported/flagged index is kept as "reported_index".
No search strategy's answer is used anywhere here.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import random
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))


def _logs(w: dict) -> list[list[float]]:
    return [[math.log(v) for v in w["samples"][c] if v > 0] for c in w["commits"]]


def best_split(xs: list[list[float]], lo: int = 0, hi: int | None = None) -> tuple[int, float, float]:
    """Best change point k in (lo, hi): -> (k, mean after - mean before, Welch t). Commits lo..hi-1."""
    hi = len(xs) if hi is None else hi
    best = (None, 0.0, 0.0, float("inf"))
    for k in range(lo + 1, hi):
        a = [v for x in xs[lo:k] for v in x]
        b = [v for x in xs[k:hi] for v in x]
        if len(a) < 2 or len(b) < 2:
            continue
        ma, mb = statistics.fmean(a), statistics.fmean(b)
        sse = sum((v - ma) ** 2 for v in a) + sum((v - mb) ** 2 for v in b)
        if sse < best[3]:
            se = math.sqrt(statistics.variance(a) / len(a) + statistics.variance(b) / len(b)) or 1e-12
            best = (k, mb - ma, (mb - ma) / se, sse)
    return best[0], best[1], best[2]


def welch_t(a: list[float], b: list[float]) -> float:
    if len(a) < 2 or len(b) < 2:
        return 0.0
    se = math.sqrt(statistics.variance(a) / len(a) + statistics.variance(b) / len(b)) or 1e-12
    return (statistics.fmean(b) - statistics.fmean(a)) / se


def analyse(w: dict, boots: int = 1000, seed: int = 0) -> dict:
    xs = _logs(w)
    n = len(xs)
    k, d, t = best_split(xs)
    if k is None:
        return {"verdict": "none", "k": None}
    local_t = welch_t(xs[k - 1], xs[k])
    rng = random.Random(seed)
    same = 0
    for _ in range(boots):
        rs = [[rng.choice(x) for _ in x] for x in xs]
        same += best_split(rs)[0] == k
    stability = same / boots
    second = []
    for lo, hi in ((0, k), (k, n)):
        if hi - lo >= 2:
            k2, d2, t2 = best_split(xs, lo, hi)
            if k2 is not None and abs(d2) >= abs(d) / 2 and abs(t2) >= 4:
                second.append({"k": k2, "effect": round(math.exp(d2), 4), "t": round(t2, 1)})
    eff = math.exp(d)
    if abs(d) < math.log(1.03) or abs(t) < 3:
        verdict = "none"
    elif abs(d) >= math.log(1.05) and stability >= 0.9 and abs(local_t) >= 4 and not second:
        verdict = "clear"
    else:
        verdict = "weak"
    return {"verdict": verdict, "k": k, "effect": round(eff, 4), "t": round(t, 1), "local_t": round(local_t, 1),
            "stability": round(stability, 3), "second": second}


def _git(repo, *args) -> str:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return p.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("windows")
    ap.add_argument("--out", required=True, help="clear windows, relabelled with the measured culprit")
    ap.add_argument("--report", help="markdown report (default: <out>/truth.md)")
    ap.add_argument("--cases", help="the cases JSONL the windows were recorded from (repo URLs, for commit subjects/files)")
    ap.add_argument("--boots", type=int, default=1000)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in glob.glob(str(Path(args.windows) / "*.json")) if not p.endswith("probe.jsonl"))
    repos = {}
    if args.cases:
        from perfhound.gateway.fetcher import RepoFetcher
        fetcher = RepoFetcher()
        urls = {json.loads(l)["case_id"]: json.loads(l)["repo"] for l in Path(args.cases).read_text(encoding="utf-8").splitlines() if l.strip()}
    rows, counts = [], {"clear": 0, "weak": 0, "none": 0, "agree": 0}
    for p in paths:
        w = json.loads(Path(p).read_text(encoding="utf-8"))
        if not w.get("complete"):
            continue
        res = analyse(w, boots=args.boots)
        rep = w["culprit_index"]
        counts[res["verdict"]] += 1
        repo = None
        if args.cases and w["case_id"] in urls:
            url = urls[w["case_id"]]
            repos.setdefault(url, fetcher.fetch(url))
            repo = repos[url]
        info = {}
        if repo and res["k"] is not None:
            for name, i in (("measured", res["k"]), ("reported", rep)):
                c = w["commits"][i]
                info[name] = {"sha": c[:10], "subject": _git(repo, "show", "-s", "--format=%s", c)[:90],
                              "files": _git(repo, "show", "--stat", "--format=", c).splitlines()[-1:] }
        agree = res["k"] == rep
        if res["verdict"] == "clear":
            counts["agree"] += agree
            w2 = dict(w, culprit_index=res["k"], reported_index=rep, truth=dict(res, method="change point of the recording"))
            (out / Path(p).name).write_text(json.dumps(w2), encoding="utf-8")
        rows.append((w["case_id"], res, rep, agree, info))
    lines = ["# Ground truth by exhaustive measurement\n",
             f"source: `{args.windows}` ({len(rows)} complete windows). Clear: {counts['clear']}, weak: {counts['weak']}, "
             f"no change: {counts['none']}. Among clear windows the reported culprit is the measured one in "
             f"{counts['agree']} of {counts['clear']}.\n",
             "| case | verdict | measured k | reported k | agree | effect | t | local t | stability | other change |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for cid, r, rep, agree, info in rows:
        lines.append(f"| {cid.split(':')[-1]} | {r['verdict']} | {r.get('k')} | {rep} | {'yes' if agree else 'NO'} | "
                     f"{r.get('effect', '')} | {r.get('t', '')} | {r.get('local_t', '')} | {r.get('stability', '')} | "
                     + "; ".join("k={} x{}".format(s["k"], s["effect"]) for s in r.get("second", [])) + " |")
    disagree = [(cid, info) for cid, r, rep, agree, info in rows if not agree and r["verdict"] in ("clear", "weak") and info]
    if disagree:
        lines.append("\n## Where the measured and the reported culprit differ (check the diffs by hand)\n")
        for cid, info in disagree:
            m, r = info["measured"], info["reported"]
            lines.append(f"- **{cid.split(':')[-1]}** — measured `{m['sha']}` {m['subject']} ({'; '.join(m['files'])}) · "
                         f"reported `{r['sha']}` {r['subject']} ({'; '.join(r['files'])})")
    report = Path(args.report) if args.report else out / "truth.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
