"""The whole pipeline for ONE case, live:  perfhound localize perfhound.yaml

    gateway -> trace the benchmark (which files run) -> RAG ranking -> LLM prior -> calibrate good/bad
    -> probabilistic bisection + SPRT (test error rate learned) -> check culprit vs parent -> culprit

Degrades gracefully instead of failing:
    no fastembed installed      -> BM25 ranking instead of hybrid
    LLM re-scoring only with --llm (and GEMINI_API_KEY); default: retrieval prior only
    good and bad not different   -> "no change on this machine", no culprit is invented
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from .bench import BenchmarkRunner, EnvManager, infer_env
from .coverage import split_by_execution
from .gateway import Gateway, RegressionCase
from .gateway.fetcher import RepoFetcher
from .gateway.gitcmd import run_git
from .gateway.local_git import parse_git_date
from .llm import CachedLLM, GeminiClient, prioritize
from .rag.documents import build_commit_documents, build_query
from .rag.retriever import rank_candidates, rank_hybrid
from .search import LiveSource, localize
from .search.scheduler import Confirmation
from .search.sprt import Calibration

META = ("message", "paths", "functions")


def _ranker(choice: str, log):
    if choice in ("auto", "hybrid"):
        try:
            from .rag.embeddings import CachedEmbedder, FastEmbedEmbedder

            emb = CachedEmbedder(FastEmbedEmbedder("jinaai/jina-embeddings-v2-base-code"))
            log("retrieval: hybrid (BM25 + jina-embeddings-v2-base-code)")
            return lambda q, docs: rank_hybrid(q, docs, emb)
        except Exception as e:          # fastembed missing, model download blocked ...
            if choice == "hybrid":
                raise
            log(f"retrieval: BM25 (dense model unavailable: {str(e)[:80]})")
    else:
        log("retrieval: BM25")
    return lambda q, docs: rank_candidates(q, docs, fields=META)


def _llm(choice: str, model: str | None, log):
    if choice == "none":
        log("LLM: off (--no-llm)")
        return None
    if not os.environ.get("GEMINI_API_KEY"):
        log("LLM: off (GEMINI_API_KEY not set) - retrieval prior only")
        return None
    client = GeminiClient(model) if model else GeminiClient()
    log(f"LLM: {client.model}")
    return CachedLLM(client)


def commit_date(repo, ref: str) -> datetime:
    """Committer date of `ref` (sha, branch or tag).

    `ref` may be an annotated tag (e.g. networkx-3.3): it is peeled to its commit, otherwise `git show`
    prints the tag header (tagger, PGP signature) before the date. parse_git_date also reads "Z" on 3.10.
    """
    iso, epoch = run_git(repo, "show", "-s", "--format=%cI%x00%ct", ref + "^{commit}").stdout.strip().split("\x00")
    return parse_git_date(iso, epoch)


def localize_case(case: RegressionCase, *, retriever: str = "auto", llm: str = "auto", model: str | None = None,
                  top_k: int = 10, w: float = 0.7, eps: float = 0.05, dry_run: bool = False, python: str | None = None,
                  runner_options: dict | None = None, log=print, github=None, execution: bool = True,
                  score_all: bool = True, batch_size: int = 20, strategy: str = "hybrid",
                  queue_size: int = 5) -> dict:
    t_start = time.perf_counter()
    lat: dict[str, float] = {}                 # latency of every stage, seconds

    def mark(stage: str, t0: float) -> float:
        now = time.perf_counter()
        lat[stage] = round(lat.get(stage, 0.0) + now - t0, 3)
        return now

    t = t_start
    hidden = case.for_localizer()
    fetcher = RepoFetcher()
    repo = fetcher.fetch(case.repo)
    with Gateway.for_case(hidden, fetcher=fetcher, github=github) as gw:
        cands = sorted(gw.candidates_for(hidden), key=lambda c: c.position)
        gst = gw.last_stats
        gateway_info = {"candidates": len(cands), "seconds": round(gst.seconds, 2),
                        "from_cache": gst.commit_cache_hits, "github": github is not None,
                        "github_with_pr": gst.github_with_pr, "github_requests": gst.github_requests,
                        "github_warnings": list(gst.github_warnings)}
        if github is not None:
            st = gw.last_stats
            log(f"GitHub: PR found for {st.github_with_pr}/{len(cands)} commits ({st.github_requests} requests)")
            for w in st.github_warnings:
                log(f"  warning: {w}")
    if not cands:
        raise ValueError("no commits between good and bad")
    t = mark("gateway: commits + analysis + GitHub", t)
    good = run_git(repo, "rev-parse", "--verify", case.good + "^{commit}").stdout.strip()
    log(f"{len(cands)} candidate commits between {case.good} and {case.bad}")

    def read_at_bad(path: str):
        p = run_git(repo, "show", f"{case.bad}:{path}", check=False)
        return p.stdout if p.returncode == 0 else None

    b = case.benchmark
    if python is None and b is not None:
        if b.framework == "script" or b.params.get("python") or b.params.get("requirements"):
            python = str(EnvManager().python_for(infer_env(case, commit_date(repo, case.bad))))
        else:
            python = sys.executable        # command benchmarks: your environment (setup: can install into it)
    t = mark("benchmark environment (uv)", t)

    # which files does the benchmark actually run? (one traced run at `bad`; script workloads only)
    executed = None
    if b is not None and b.framework == "script" and execution:
        with BenchmarkRunner(case, repo, python, log=lambda m: None, **(runner_options or {})) as tracer:
            executed = tracer.trace_files(run_git(repo, "rev-parse", case.bad + "^{commit}").stdout.strip())
    t = mark("execution trace", t)
    touching, hits = split_by_execution(cands, executed)
    if executed:
        log(f"execution: the benchmark runs code in {len(executed)} repository files; "
            f"{len(touching)} of {len(cands)} commits change one of them")
        if not touching:
            log("  (no commit changes an executed file - the cause is indirect; execution prior not used)")
    elif b is not None and b.framework == "script" and execution:
        log("execution: trace failed - prior without execution information")

    docs = build_commit_documents(cands)
    ranking = _ranker(retriever, log)(build_query(hidden, read_file=read_at_bad), docs)
    t = mark("retrieval (BM25)", t)
    k = max(top_k, min(20, len(touching))) if touching else top_k
    llm_client = _llm(llm, model, log)
    if llm_client is not None and score_all:
        log(f"LLM: scoring all {len(cands)} commits in batches of {batch_size}")
    prior = prioritize(hidden, docs, ranking, llm_client, top_k=k, w=w, eps=eps,
                       touching=touching, executed=sorted(executed) if touching else None,
                       score_all=score_all, batch_size=batch_size, log=log)
    t = mark("LLM scoring", t)
    if prior.error:
        log(f"LLM failed, using the retrieval prior: {prior.error[:200]}")
    by_sha = {c.sha: c for c in cands}
    log("\nmost suspicious commits (prior):")
    for sha in prior.ranking()[:5]:
        c = by_sha[sha]
        why = prior.reasons.get(sha, "")
        log(f"  {prior.probs[sha]:6.1%}  {c.short_sha}  {c.subject[:60]}" + (f"\n          {why[:110]}" if why else ""))
    report = {"case": case.case_id, "repo": case.repo, "good": case.good, "bad": case.bad, "candidates": len(cands),
              "executed_files": sorted(executed) if executed else None,
              "commits_touching_executed_code": len(touching),
              "gateway": gateway_info,
              "llm_scores": {sha: round(v, 3) for sha, v in prior.llm_scores.items()},
              "retrieval_llm": {"llm_used": prior.llm_ok, "llm_error": prior.error,
                                "llm_scored": len(prior.llm_scores) if prior.llm_ok else 0,
                                "top": [{"commit": sha, "probability": round(prior.probs[sha], 5),
                                         "subject": by_sha[sha].subject, "reason": prior.reasons.get(sha, ""),
                                         "touches_executed_code": sha in touching}
                                        for sha in prior.ranking()[:10]]},
              "prior": {by_sha[s].sha: round(p, 5) for s, p in prior.probs.items()}, "llm_used": prior.llm_ok,
              "latency": lat}
    if dry_run:
        return report

    if b is None:
        raise ValueError("the case has no benchmark: add one to perfhound.yaml")
    commits = [good] + [c.sha for c in cands]
    order = [prior.probs[c.sha] for c in cands]

    report["test_log"] = []

    clock = {"t": time.perf_counter()}

    def on_step(event, post):
        now = time.perf_counter()
        stage = ("calibration" if isinstance(event, Calibration) else
                 "queue checks (paired SPRT)" if isinstance(event, Confirmation) and event.phase == "queue" else
                 "final check (paired SPRT)" if isinstance(event, Confirmation) else "bisection tests (SPRT)")
        lat[stage] = round(lat.get(stage, 0.0) + now - clock["t"], 3)
        clock["t"] = now
        if isinstance(event, Calibration):
            lv = event.levels
            report["calibration"] = {"good_seconds": math.exp(lv.good), "bad_seconds": math.exp(lv.bad),
                                     "ratio": round(lv.ratio, 4), "runs_each": len(event.good_samples),
                                     "noise": round(lv.sigma, 4), "changed": event.changed}
            log(f"\ncalibration: good {math.exp(lv.good):.4g} -> bad {math.exp(lv.bad):.4g} {b.unit} "
                f"(ratio {lv.ratio:.3f}, {len(event.good_samples)} runs each) "
                + ("- change confirmed" if event.changed else "- NO significant change"))
            return
        if isinstance(event, Confirmation):
            c = by_sha.get(event.commit)
            name = c.short_sha if c else event.commit[:7]
            if event.phase == "queue":
                if event.rank == 1:
                    log(f"\nqueue: checking the top suspects of the ranking, parent vs suspect (paired SPRT)")
                verdict = "ACCEPT -> culprit" if event.confirmed else ("REJECT (no decision, forced)" if event.forced
                                                                     else "REJECT")
                log(f"  suspect #{event.rank} {name} (prior {event.prior:.1%}): {event.pairs} pairs, ratio "
                    f"{event.ratio:.3f} (good->bad {event.expected:.3f}), LLR {event.llr:+.2f} -> {verdict}")
            else:
                ok = "ACCEPT - jump confirmed" if event.confirmed else "REJECT - no jump, searching on"
                log(f"  check {name} against its parent ({event.pairs} pairs, paired SPRT): "
                    f"ratio {event.ratio:.3f} (good->bad {event.expected:.3f}), LLR {event.llr:+.2f} - {ok}")
            return
        if not report["test_log"]:
            log("\nbisection: probabilistic bisection + SPRT over the remaining commits")
        c = by_sha.get(event.commit)
        report["test_log"].append({"position": event.index, "commit": event.commit,
                                   "subject": c.subject if c else "", "verdict": event.verdict,
                                   "runs": event.samples, "forced": event.forced, "top_after": round(max(post), 4)})
        log(f"  test {event.index:>3} {c.short_sha if c else event.commit[:7]}  -> {event.verdict:<4} "
            f"({event.samples} runs{', forced' if event.forced else ''})  top suspect now {max(post):.0%}")

    t = time.perf_counter()
    with BenchmarkRunner(case, repo, python, log=lambda m: None, **(runner_options or {})) as runner:
        clock["t"] = time.perf_counter()
        lat["benchmark setup (worktrees)"] = round(clock["t"] - t, 3)
        src = LiveSource(runner)
        res = localize(src, commits, order, on_step=on_step, strategy=strategy, queue_size=queue_size)
    report.update({"stopped": res.stopped, "culprit": res.culprit if res.stopped != "uncertain" else None,
                   "confidence": round(res.confidence, 4),
                   "runs": res.runs, "calibration_runs": res.calibration_runs, "tests": res.tests,
                   "strategy": strategy, "strategy_used": res.strategy_used,
                   "queue_checks": [{"rank": cf.rank, "commit": cf.commit, "parent": cf.parent,
                                     "prior": round(cf.prior or 0, 5), "pairs": cf.pairs,
                                     "ratio": round(cf.ratio, 4), "expected": round(cf.expected, 4),
                                     "llr": round(cf.llr, 3), "forced": cf.forced,
                                     "decision": "accept" if cf.confirmed else "reject"}
                                    for cf in res.confirmations if cf.phase == "queue"],
                   "confirmations": [{"commit": cf.commit, "parent": cf.parent, "pairs": cf.pairs,
                                      "ratio": round(cf.ratio, 4), "expected": round(cf.expected, 4),
                                      "llr": round(cf.llr, 3), "confirmed": cf.confirmed}
                                     for cf in res.confirmations if cf.phase != "queue"],
                   "seconds": round(time.perf_counter() - t_start, 1)})
    lat["total"] = report["seconds"]
    report["benchmark_seconds"] = {k: round(v, 2) for k, v in runner.seconds.items()}
    report["seconds_per_run"] = round((runner.seconds["samples"]) / max(res.runs, 1), 3)
    if res.stopped == "uncertain":
        top = sorted(range(len(res.posterior)), key=lambda i: -res.posterior[i])[:3]
        report["suspects"] = [{"commit": commits[i + 1], "probability": round(res.posterior[i], 4),
                               "subject": by_sha[commits[i + 1]].subject} for i in top]
        log("\nNO CONFIDENT CULPRIT: the measurements contradict each other (too noisy on this machine).")
        log("  most likely commits:")
        for sp in report["suspects"]:
            log(f"    {sp['probability']:6.1%}  {sp['commit'][:7]}  {sp['subject'][:70]}")
        log("  -> close other programs, raise --repeat, or check them with scripts/check_commits.py")
    elif res.culprit:
        c = by_sha[res.culprit]
        report["culprit_subject"] = c.subject
        log(f"\nCULPRIT: {c.sha}\n  {c.subject}\n  confidence {res.confidence:.1%}, {res.runs} benchmark runs "
            f"({res.calibration_runs} for calibration), {res.tests} tests")
        cf = next((x for x in reversed(res.confirmations) if x.commit == res.culprit and x.confirmed), None)
        if cf:
            how = f"queue suspect #{cf.rank}" if cf.phase == "queue" else "bisection"
            log(f"  found by: {how}; verified: parent -> culprit ratio {cf.ratio:.3f} "
                f"(paired SPRT, {cf.pairs} alternating pairs)")
        if res.stopped == "budget":
            log("  (test budget reached before the target confidence - treat as a lead, not a verdict)")
    else:
        log("\nNo culprit: good and bad do not differ significantly on this machine.")
    return report


def write_report(report: dict, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(report, indent=2), encoding="utf-8")
