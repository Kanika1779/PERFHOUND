"""Independent recordings: ground truth from one session, replay on another (no injected noise).

    python scripts/independent_validation.py --out results/paper_v2/independent.md

Sets (truth = culprit measured on the ORIGINAL laptop recording, which equals the label in every clear window):
  gh1, gh2   the 14 clear SWE-fficiency windows re-recorded on GitHub-hosted runners (two separate runner sessions;
             hardware in results/windows_gh/session*/runner_*.txt), priors results/priors.jsonl
  noisy      3 pandas 100-commit windows re-recorded on the laptop under real background load
             (scripts/load_noise.py, 10 workers), priors results/priors_pandas100_bm25.jsonl
Under time-varying real load the 14 extra endpoint samples (taken after all rounds, measure_windows.py) were shifted
against the interleaved round samples (pandas-asv-86: good +19 %), which biases every method's calibration; the
"noisy_rounds" set therefore keeps only the 6 endpoint samples taken in the interleaved rounds.
For each set: the recording's own verdict (find_truth) and whether its change point equals the original truth;
the machine noise; the effect size against the original recording; and a replay of all methods with NO added noise.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from find_truth import analyse  # noqa: E402
from paper_numbers import METHODS, case_mean, machine_noise  # noqa: E402
from replay_experiments import boot, load  # noqa: E402

SETS = [("gh1", "GitHub runners, session 1 (SWE, 14)", "results/windows_gh/session1", "results/windows_swe_truth",
         "results/priors.jsonl"),
        ("gh2", "GitHub runners, session 2 (SWE, 14)", "results/windows_gh/session2", "results/windows_swe_truth",
         "results/priors.jsonl"),
        ("noisy", "laptop under real load (pandas 100, 3), all endpoint samples", "results/windows_pandas100_noisy",
         "results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl"),
        ("noisy_rounds", "laptop under real load (pandas 100, 3), endpoint samples from the interleaved rounds only",
         "results/windows_pandas100_noisy", "results/windows_pandas100_truth", "results/priors_pandas100_bm25.jsonl")]


def effect(w, k):
    g = st.median(math.log(v) for v in w["samples"][w["commits"][0]])
    b = st.median(math.log(v) for v in w["samples"][w["commits"][-1]])
    return math.exp(b - g)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=50)
    a = ap.parse_args()
    J = {}
    L = ["# Independent recordings (scripts/independent_validation.py)", ""]
    hw = {}
    for p in sorted(Path("results/windows_gh").glob("session*/runner_*.txt")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("Model name"):
                m = line.split(":", 1)[1].strip()
                hw[m] = hw.get(m, 0) + 1
    L += ["GitHub runner CPUs (jobs): " + "; ".join(f"{m} ({n})" for m, n in sorted(hw.items())), ""]
    J["runner_cpus"] = hw
    for key, title, rec_dir, orig_dir, priors in SETS:
        ws = load(rec_dir, priors)
        orig = {w["case_id"]: w for w in load(orig_dir, priors)}
        ws = [w for w in ws if w["case_id"] in orig]
        if key == "noisy_rounds":   # the 14 extra endpoint samples were taken after all rounds, under a different load
            for w in ws:
                for c in (w["commits"][0], w["commits"][-1]):
                    w["samples"][c] = w["samples"][c][:6]
        rows = []
        for w in ws:
            o = orig[w["case_id"]]
            assert w["commits"] == o["commits"], w["case_id"]
            v = analyse(w)
            rows.append({"case": w["case_id"].split(":")[-1].split("__real")[0].split("__n100")[0],
                         "verdict": v["verdict"], "k_measured": v.get("k"), "k_truth": o["culprit_index"],
                         "effect_new": effect(w, o["culprit_index"]), "effect_orig": effect(o, o["culprit_index"])})
            w["culprit_index"] = o["culprit_index"]     # truth from the ORIGINAL recording
        shift = []
        for w in ws:
            for c in (w["commits"][0], w["commits"][-1]):
                v = w["samples"][c]
                if len(v) > 6:
                    shift.append(abs(st.median(math.log(x) for x in v[6:]) - st.median(math.log(x) for x in v[:6])))
        verdicts = {x: sum(r["verdict"] == x for r in rows) for x in ("clear", "weak", "none")}
        agree = sum(r["verdict"] == "clear" and r["k_measured"] == r["k_truth"] for r in rows)
        noise_new, noise_orig = machine_noise(ws), machine_noise(list(orig.values()))
        L += [f"## {title}", "",
              f"verdicts on this recording: {verdicts}; clear and same change point as the original: {agree}/{len(rows)}",
              f"machine noise (median within-commit sd of log): {noise_new:.3f} (original recording {noise_orig:.3f})",
              f"endpoint shift, extra vs round samples (max |log|): {max(shift) if shift else 0:.3f}",
              "", "| case | verdict | measured k | truth k | effect here | effect original |", "|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['case']} | {r['verdict']} | {r['k_measured']} | {r['k_truth']} | {r['effect_new']:.3f} | "
                     f"{r['effect_orig']:.3f} |")
        L += ["", "Replay on this recording, no added noise, truth from the original recording:", "",
              "| method | correct | wrong+confident (count, %, 95 % CI) | unresolved | no change | mean runs | reuse % |",
              "|---|---|---|---|---|---|---|"]
        J[key] = {"verdicts": verdicts, "agree": agree, "n": len(rows), "noise": noise_new, "noise_orig": noise_orig,
                  "cases": rows, "methods": {}}
        n = len(ws) * a.repeats
        for m in METHODS:
            per = [case_mean(w, m, 0.0, a.repeats) for w in ws]
            wc = boot([100 * p["wrong_conf"] for p in per])
            cnt = lambda k: round(sum(p[k] for p in per) * a.repeats)
            J[key]["methods"][m] = {"correct": cnt("correct"), "wrong": cnt("wrong_conf"), "wrong_ci": wc,
                                    "reuse": 100 * sum(p["reused"] for p in per) / max(1e-9, sum(p["runs"] for p in per)),
                                    "unresolved": cnt("unresolved"), "no_change": cnt("no_change"),
                                    "runs": st.mean(p["runs"] for p in per), "n": n}
            L.append(f"| {m} | {cnt('correct')}/{n} | {cnt('wrong_conf')}/{n} ({wc[0]:.1f} %, {wc[1]:.1f}–{wc[2]:.1f}) | "
                     f"{cnt('unresolved')} | {cnt('no_change')} | {st.mean(p['runs'] for p in per):.1f} | "
                     f"{J[key]['methods'][m]['reuse']:.0f} |")
            print(L[-1], flush=True)
        L.append("")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(a.out).with_suffix(".json").write_text(json.dumps(J, indent=1, default=float), encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
