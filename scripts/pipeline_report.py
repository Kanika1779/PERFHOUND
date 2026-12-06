"""Run the WHOLE pipeline on one perfhound.yaml case and write result.md - the result of every step.

    python scripts/pipeline_report.py examples/networkx_regression.yaml --out results/networkx_pipeline
    python scripts/pipeline_report.py examples/networkx_regression.yaml --out results/networkx_pipeline --github --expected eec4012

Steps: 1 gateway (commits + PRs)  2 code analysis  3 execution trace  4 LLM scores every commit -> ranking
       5 calibration (good vs bad)  6 suspicion queue: top suspects, parent vs suspect SPRT (Accept / Reject)
       7 bisection + SPRT if the queue rejected them all, with a final parent check  8 culprit + its information
       9 check against the known answer (only with --expected, or `culprit:` in the yaml)
Writes into --out:  result.md  report.json  range.json  run.log
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

from perfhound.gateway.range_fetch import fetch_range
from perfhound.gateway.sources.yaml_spec import load_spec
from perfhound.localize import localize_case

OK, WARN, FAIL = "✅", "⚠️", "❌"


def _ms(x):
    return f"{x * 1000:.3f} ms"


def _short(sha):
    return (sha or "")[:7]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out", required=True, help="folder for result.md, report.json, range.json, run.log")
    ap.add_argument("--case", help="case name, if the yaml has several")
    ap.add_argument("--expected", help="known culprit (sha prefix) - only to score the result at the end")
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--retriever", choices=["auto", "hybrid", "bm25"], default="auto",
                    help="bm25 avoids the optional dense model (large memory on long ranges)")
    ap.add_argument("--github", action="store_true", help="PRs + linked issues (needs GitHub access)")
    ap.add_argument("--github-fields", choices=["title", "title+body"], default="title")
    ap.add_argument("--repeat", type=int, default=5, help="repetitions inside one benchmark process")
    ap.add_argument("--strategy", choices=["hybrid", "queue", "bisect"], default="hybrid")
    ap.add_argument("--stat", choices=["mean", "median", "min"], default="mean",
                    help="how one process's repetitions become one sample; 'min' is steadiest on a noisy laptop "
                         "(use mean for workloads with caches: the cold first call matters there)")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cases = load_spec(args.spec)
    case = next((c for c in cases if not args.case or c.case_id.endswith(":" + args.case)), None)
    if case is None:
        raise SystemExit("no such case")
    expected = args.expected or case.culprit
    lines: list[str] = []

    def log(msg=""):
        print(msg, flush=True)
        lines.append(str(msg))

    t0 = time.perf_counter()
    log("== step 1: gateway")
    rng = fetch_range(case.repo, case.good, case.bad, out=out / "range.json", github=args.github, log=log)
    by_sha = {c["sha"]: c for c in rng["commits"]}

    log("\n== steps 2-8: perfhound localize")
    github = None
    if args.github:
        from perfhound.__main__ import _github_provider
        github = _github_provider(args.github_fields)
    rep = localize_case(case, retriever=args.retriever, llm="none" if args.no_llm else "auto", github=github, log=log,
                        runner_options={"inner_repeat": args.repeat, "stat": args.stat}, strategy=args.strategy)
    total = time.perf_counter() - t0
    (out / "report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    (out / "run.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "result.md").write_text(render(case, args, rng, by_sha, rep, expected, total), encoding="utf-8")
    print(f"\nwritten: {out / 'result.md'}")
    return 0


def render(case, args, rng, by_sha, rep, expected, total) -> str:
    md: list[str] = []
    w = md.append
    culprit = rep.get("culprit")
    stopped = rep.get("stopped")
    exp_full = next((s for s in by_sha if expected and s.startswith(expected)), None) if expected else None
    gw, rl, cal = rep.get("gateway", {}), rep.get("retrieval_llm", {}), rep.get("calibration")
    tests, confs = rep.get("test_log", []), rep.get("confirmations", [])
    executed = rep.get("executed_files") or []
    touching = rep.get("commits_touching_executed_code", 0)
    analyzed = sum(1 for c in rng["commits"] if c.get("changed_functions") or c.get("added_functions")
                   or c.get("deleted_functions"))

    # ---------------------------------------------------------------- summary
    w(f"# Perfhound result — {case.case_id.split(':', 1)[-1]}\n")
    w(f"- **Repository:** {case.repo}")
    w(f"- **Range:** `{case.good}` (good) → `{case.bad}` (bad), direction: {case.direction}")
    w(f"- **Run:** {datetime.now():%Y-%m-%d %H:%M}, {platform.system()} {platform.release()}, "
      f"Python {platform.python_version()}, LLM {'off' if args.no_llm else ('on' if rl.get('llm_used') else 'requested but not used')}, "
      f"GitHub {'on' if args.github else 'off'}, {args.repeat} repetitions per run ({args.stat}), "
      f"total {total / 60:.1f} min\n")

    if stopped == "confident" and culprit:
        final = f"{OK} culprit `{_short(culprit)}` — {by_sha.get(culprit, {}).get('message', '').splitlines()[0][:80]}"
    elif stopped == "uncertain":
        final = f"{WARN} no confident culprit (measurements contradict each other)"
    elif stopped == "no_change":
        final = f"{WARN} good and bad do not differ on this machine — nothing to localize"
    else:
        final = f"{WARN} best guess `{_short(culprit)}` (test budget reached)"
    w(f"## Final answer\n\n**{final}**\n")
    if exp_full:
        hit = culprit == exp_full and stopped == "confident"
        if hit:
            verdict = "MATCH " + OK
        elif stopped in ("no_change", "uncertain"):
            verdict = "NO ANSWER " + WARN + " (no culprit named - not a wrong answer)"
        else:
            verdict = "MISS " + FAIL
        w(f"Known culprit: `{_short(exp_full)}` → **{verdict}**\n")

    w("## Every step at a glance\n")
    w("| # | Step | Result | Status |")
    w("|---|---|---|---|")
    gh = f", {rng['stats']['with_pr']} with a PR ({rng['stats']['github_requests']} GitHub requests)" if args.github else ""
    w(f"| 1 | Gateway: fetch commits | {rng['count']} commits{gh}, {rng['stats']['seconds']} s | {OK if rng['count'] else FAIL} |")
    w(f"| 2 | Code analysis | changed functions found in {analyzed} of {rng['count']} commits | {OK} |")
    w(f"| 3 | Execution trace | benchmark runs {len(executed)} project files; {touching} commits change them | "
      f"{OK if executed and touching else WARN} |")
    rank = None
    if exp_full and rep.get("prior"):
        order = sorted(rep["prior"], key=lambda s: -rep["prior"][s])
        rank = order.index(exp_full) + 1 if exp_full in order else None
    llm_txt = f"LLM scored {rl.get('llm_scored', 0)} of {rep['candidates']} commits" if rl.get("llm_used") else ("LLM off" if args.no_llm else f"LLM failed: {(rl.get('llm_error') or '')[:60]}")
    rank_txt = f"; known culprit ranked {rank} of {rep['candidates']}" if rank else ""
    w(f"| 4 | LLM scores every commit -> ranking | {llm_txt}, top suspect `{_short(rl.get('top', [{}])[0].get('commit'))}`{rank_txt} | "
      f"{OK if (not rank or rank <= 20) else WARN} |")
    if cal:
        w(f"| 5 | Calibration (good vs bad) | {_ms(cal['good_seconds'])} → {_ms(cal['bad_seconds'])}, ratio {cal['ratio']}, "
          f"{cal['runs_each']} runs each | {OK if cal['changed'] else WARN} |")
    queue = rep.get("queue_checks", [])
    if queue:
        acc = next((q for q in queue if q["decision"] == "accept"), None)
        txt = (f"suspect #{acc['rank']} `{_short(acc['commit'])}` ACCEPTED after {len(queue)} check(s)" if acc else
               f"top {len(queue)} suspects all REJECTED -> bisection")
        w(f"| 6 | Suspicion queue (parent vs suspect SPRT) | {txt} | {OK if acc else WARN} |")
    else:
        w(f"| 6 | Suspicion queue | {'skipped (strategy bisect)' if args.strategy == 'bisect' else 'no clear top suspects (flat ranking)' if cal and cal['changed'] else 'not reached'} | — |")
    flips = len({t['commit'] for t in tests}) < len(tests) and any(
        len({x['verdict'] for x in tests if x['commit'] == t['commit']}) > 1 for t in tests)
    if tests or confs:
        last = confs[-1] if confs else None
        chk = (f"; final check `{_short(last['commit'])}` ratio {last['ratio']} -> "
               f"{'ACCEPT' if last['confirmed'] else 'REJECT'}") if last else ""
        w(f"| 7 | Bisection + SPRT | {len(tests)} tests{chk}"
          f"{' — some commits got contradictory verdicts' if flips else ''} | "
          f"{OK if last and last['confirmed'] else WARN} |")
    else:
        w(f"| 7 | Bisection + SPRT | {'not needed (queue found it)' if queue and any(q['decision'] == 'accept' for q in queue) else 'not reached'} | — |")
    w(f"| · | Cost | {rep.get('runs', 0)} benchmark runs ({rep.get('calibration_runs', 0)} calibration), {rep.get('seconds', 0)} s | |")
    lat = rep.get("latency", {})
    if lat:
        top = max(((k, v) for k, v in lat.items() if k != "total"), key=lambda kv: kv[1], default=(None, 0))
        w(f"| · | Latency | {total:.0f} s end to end (gateway {rng['stats']['seconds']} s + localize {rep.get('seconds', 0)} s); "
          f"largest part: {top[0]} {top[1]:.0f} s | |")
    w(f"| 8 | Result | {final} | |")
    w("")

    # ---------------------------------------------------------------- details
    w("## Step 1 — Gateway\n")
    w(f"- good `{rng['good']['ref']}` = `{rng['good']['sha'][:10]}`, bad `{rng['bad']['ref']}` = `{rng['bad']['sha'][:10]}` "
      f"(landed {rng['bad'].get('landed_at', '')[:10]})")
    w(f"- {rng['count']} first-parent commits, {rng['stats']['seconds']} s, {rng['stats']['from_cache']} from cache")
    if args.github:
        w(f"- GitHub: {rng['stats']['with_pr']} commits with a PR, {rng['stats']['github_requests']} requests")
    for x in rng.get("warnings", []):
        w(f"- warning: {x}")
    w("- full data: `range.json`\n")

    w("## Step 2 — Code analysis\n")
    w(f"- {analyzed} of {rng['count']} commits change, add or delete at least one function (Python/Java parser)\n")

    w("## Step 3 — Execution trace\n")
    if executed:
        w(f"The timed benchmark code runs Python code in these {len(executed)} project files:\n")
        for f in executed:
            w(f"- `{f}`")
        w(f"\n{touching} of {rep['candidates']} commits change at least one of them; the others are down-weighted.\n")
    else:
        w("Not available (command benchmark or trace failed) — ranking without execution information.\n")

    w("## Step 4 — LLM suspicion scores -> ranking (top 10 shown; every commit has a score in report.json)\n")
    w("| rank | commit | probability | runs benchmark code? | subject | LLM reason |")
    w("|---|---|---|---|---|---|")
    for i, t in enumerate(rl.get("top", []), 1):
        mark = " **(known culprit)**" if exp_full and t["commit"] == exp_full else ""
        w(f"| {i} | `{_short(t['commit'])}`{mark} | {t['probability']:.1%} | {'yes' if t['touches_executed_code'] else 'no'} | "
          f"{t['subject'][:60].replace('|', '/')} | {t['reason'][:90].replace('|', '/')} |")
    if rank and rank > 10:
        w(f"\nKnown culprit `{_short(exp_full)}`: rank {rank}, probability {rep['prior'][exp_full]:.2%}.")
    w("")

    w("## Step 5 — Calibration\n")
    if cal:
        w(f"- good: {_ms(cal['good_seconds'])}, bad: {_ms(cal['bad_seconds'])}, ratio **{cal['ratio']}**, "
          f"{cal['runs_each']} runs each, noise ≈ {cal['noise'] * 100:.1f} % per run")
        w(f"- {'change confirmed — localizing' if cal['changed'] else 'NO significant change — nothing to localize'}\n")
    else:
        w("- not run\n")

    w("## Step 6 — Suspicion queue (your flow: Reject / Continue / Accept)\n")
    if queue:
        w("Each top suspect of the ranking is benchmarked against its parent in alternating pairs. After every pair the "
          "SPRT adds the evidence (LLR): **Accept** at LLR ≥ +4.55 (culprit), **Reject** at LLR ≤ −2.99 (next suspect), "
          "otherwise **Continue** (one more pair).\n")
        w("| # | suspect | prior | pairs (continue) | measured ratio | expected | LLR | decision |")
        w("|---|---|---|---|---|---|---|---|")
        for q in queue:
            c = by_sha.get(q["commit"], {})
            dec = "**ACCEPT → culprit**" if q["decision"] == "accept" else ("REJECT (undecided, forced)" if q["forced"] else "REJECT")
            w(f"| {q['rank']} | `{_short(q['commit'])}` {c.get('message', '').splitlines()[0][:40].replace('|', '/') if c else ''} | "
              f"{q['prior']:.1%} | {q['pairs']} | {q['ratio']} | {q['expected']} | {q['llr']:+.2f} | {dec} |")
        w("")
    else:
        w("Not run.\n")

    w("## Step 7 — Bisection + SPRT (only if the queue rejected its suspects)\n")
    if tests:
        w("| test | position | commit | SPRT verdict | runs | top suspect after |")
        w("|---|---|---|---|---|---|")
        for i, t in enumerate(tests, 1):
            w(f"| {i} | {t['position']} | `{_short(t['commit'])}` {t['subject'][:45].replace('|', '/')} | {t['verdict']} | "
              f"{t['runs']}{' (forced)' if t['forced'] else ''} | {t['top_after']:.0%} |")
        w("")
    if confs:
        w("Final check of the bisection result, parent vs culprit (paired SPRT):\n")
        w("| candidate | parent | pairs | measured ratio | expected ratio | LLR | decision |")
        w("|---|---|---|---|---|---|---|")
        for c in confs:
            w(f"| `{_short(c['commit'])}` | `{_short(c['parent'])}` | {c['pairs']} | {c['ratio']} | {c['expected']} | "
              f"{c.get('llr', 0):+.2f} | {'ACCEPT' if c['confirmed'] else 'REJECT'} |")
        w("")
    if not tests and not confs:
        w("Not needed or not reached.\n")
    w(f"Total: {rep.get('runs', 0)} benchmark runs ({rep.get('calibration_runs', 0)} for calibration), "
      f"{rep.get('seconds', 0)} s.\n")

    if lat:
        w("## Latency — where the time went\n")
        w("| stage | seconds | share |")
        w("|---|---|---|")
        rows = [("gateway (step 1, separate fetch)", rng["stats"]["seconds"])] + \
               [(k, v) for k, v in lat.items() if k != "total"]
        for k, v in rows:
            w(f"| {k} | {v:.1f} | {v / total:.0%} |")
        w(f"| **total, end to end** | **{total:.1f}** | 100% |\n")
        bs = rep.get("benchmark_seconds", {})
        if bs:
            w(f"Benchmark runs: {rep.get('runs', 0)} runs, {rep.get('seconds_per_run', 0):.2f} s per run "
              f"(process start + {args.repeat} repetitions); git checkouts {bs.get('checkout', 0):.1f} s, "
              f"warm-up runs {bs.get('warmup', 0):.1f} s, measured runs {bs.get('samples', 0):.1f} s.")
        llm_s = lat.get("LLM scoring", 0)
        if rl.get("llm_used") and llm_s:
            nb = -(-rep["candidates"] // 20)
            w(f"LLM: {llm_s:.1f} s for {rl.get('llm_scored', 0)} commits = {nb} requests, ~{llm_s / nb:.1f} s per request "
              f"(answers are cached: a second run of the same case costs ~0 s).")
        w("")

    w("## Step 8 — Culprit and its information\n")
    if culprit and stopped != "uncertain":
        _commit_info(w, by_sha.get(culprit), rep)
    elif rep.get("suspects"):
        w("No confident culprit. Most likely commits:\n")
        for sp in rep["suspects"]:
            w(f"- `{_short(sp['commit'])}` {sp['probability']:.1%} — {sp['subject']}")
        w("")
    else:
        w("None.\n")

    if exp_full:
        w("## Step 9 — Check against the known answer\n")
        w(f"- known culprit: `{exp_full[:10]}` — {by_sha[exp_full]['message'].splitlines()[0][:90]}")
        res = ("MATCH" if culprit == exp_full and stopped == "confident" else
               "NO ANSWER (no culprit named)" if stopped in ("no_change", "uncertain") else "MISS")
        w(f"- Perfhound: `{(culprit or '-')[:10]}` ({stopped}) → **{res}**")
        w("- the known answer was used ONLY here, never by the search\n")
    w("---\nFiles: `report.json` (everything above, machine-readable), `range.json` (all commits), `run.log` (console output).")
    return "\n".join(md) + "\n"


def _commit_info(w, c, rep):
    if not c:
        w(f"`{rep.get('culprit')}` (details not in range.json)\n")
        return
    msg = c["message"].strip().splitlines()
    w(f"- **Commit:** `{c['sha']}`")
    w(f"- **Title:** {msg[0]}")
    w(f"- **Author:** {c['author']}, **date:** {c['timestamp'][:10]} (landed {str(c.get('committed_at') or '')[:10]})")
    w(f"- **Confidence:** {rep.get('confidence', 0):.1%}")
    if c.get("pr"):
        pr = c["pr"]
        w(f"- **Pull request:** #{pr.get('number')} — {pr.get('title', '')} {pr.get('url', '')}")
    files = c.get("files") or []
    w(f"- **Files changed ({len(files)}):** " + ", ".join(f"`{f['path']}` (+{f.get('additions')}/-{f.get('deletions')})" for f in files[:12])
      + (" …" if len(files) > 12 else ""))
    fns = list(c.get("changed_functions") or []) + [f"+{x}" for x in c.get("added_functions") or []] + \
        [f"-{x}" for x in c.get("deleted_functions") or []]
    if fns:
        w("- **Functions changed:** " + ", ".join(f"`{x}`" for x in fns[:15]) + (" …" if len(fns) > 15 else ""))
    body = "\n".join(msg[1:]).strip()
    if body:
        w("\n<details><summary>Full commit message</summary>\n\n```\n" + body[:3000] + "\n```\n</details>")
    w("")


if __name__ == "__main__":
    sys.exit(main())
