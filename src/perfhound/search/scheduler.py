"""Step 6: Scheduler - which commit to benchmark next, and when to stop.

Commits are a line:  c0 = good (known good) , c1 ... cn  (cn = bad).  Exactly one ci is the
culprit: every commit before it behaves like good, it and every commit after behave like bad.
Testing cm answers "is the culprit at or before m?".

Algorithm: PROBABILISTIC BISECTION (Horstein 1963; Waeber, Frazier & Henderson 2013).
    posterior <- prior over c1..cn               (uniform = git bisect; RAG+LLM = Perfhound)
    repeat:
        m <- weighted median: P(culprit <= m) closest to 1/2      (most informative test)
        verdict <- tester(cm)                                      (SPRT or fixed k samples)
        soft update with the tester's error rate e:
            verdict "bad"  -> j <= m  times (1 - e),  j > m  times e
            verdict "good" -> j <= m  times e,        j > m  times (1 - e)
    until max posterior >= confidence (or the test budget is spent)
Soft updates mean a wrong verdict is never fatal: it costs extra tests, the evidence recovers.
update="hard" (e = 0) is classic bisection: a wrong verdict eliminates the culprit for good.

Measured on simulated 20-commit windows (tests/test_scheduler.py; noise 8 %, culprit random):
                               40 % change, clean      15 % change, 10 % 3x spikes
    git bisect, 1 run/step       100 %, 14.4 runs        33 %, 26 runs
    git bisect, 5 runs/step      100 %, 31.8 runs        57 %, 41 runs
    PBA + SPRT, uniform prior    100 %, 22.7 runs        81 %, 49 runs
    PBA + SPRT, right prior      100 %, 13.8 runs        83 %, 31 runs
    PBA + SPRT, wrong prior      100 %, 23.8 runs        81 %, 52 runs
  -> a good prior saves ~40 % of runs; a wrong one costs ~5 %, never accuracy. On big clean
     changes plain bisection is as cheap as we are - our edge is noise (accuracy) + prior (runs).
  error e: 0.02 saves 2-6 runs but loses ~2 % accuracy under spikes; kept at 0.05 (safer).

Cost reported = benchmark runs (samples), INCLUDING the calibration of good and bad that every
method needs - that is what a developer pays for.

ROBUSTNESS UPDATE (2026-10-06) after a real failure: networkx 3.2 -> 3.3 on a Windows laptop (18 % slowdown,
~12 % noise per run) named the WRONG commit with "95.8 %" confidence - the same commit was called good
and bad 7 times, yet a fixed e = 0.05 turned that into certainty. Three changes, all on by default:
  1. error="auto": the test error rate is LEARNED (Bayesian mixture over ERROR_GRID). Consistent verdicts
     -> like e = 0.05; contradictions -> large e -> flat posterior -> more tests instead of false certainty.
  2. anchor=True: one fresh good OR bad run per test; the SPRT compares against recent levels, so slow
     drift of the machine (thermal, background apps) no longer turns good commits "bad".
  3. confirm=True: before naming a culprit, it is measured against its parent in alternating pairs
     (drift cancels in each pair). No jump -> pushed down, search continues; 3 failures -> "uncertain".
Simulated (208 commits, 18 % change, wrong 57 % prior, 100 windows; /tmp sim in the session log):
                            old: correct / CONFIDENT-WRONG / runs     new: correct / CONFIDENT-WRONG / runs
    noise 8 %                     0.97 / 0.03 / 52                         1.00 / 0.00 / 92
    noise 12 %                    0.78 / 0.08 / 79                         0.85 / 0.01 / 155
    noise 12 % + drift            0.49 / 0.33 / 94                         0.59 / 0.02 / 267
  Price: ~2-3x the runs. The rest of the new method's misses are "uncertain"/"budget" (it says it does
  not know) instead of a wrong answer. error=0.05, anchor=False, confirm=False = the original method.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence

from .sprt import BAD, GOOD, Levels, Verdict, calibrate, classify, estimate_levels


class SPRTTester:
    """Sample until the SPRT is sure (Step 5)."""

    def __init__(self, **sprt_kw) -> None:
        self.kw = sprt_kw
        self.name = "sprt"

    def run(self, source, commit: str, levels: Levels) -> Verdict:
        return classify(source, commit, levels, **self.kw)


class FixedTester:
    """What people do by hand: k runs, compare the median with the midpoint between good and bad."""

    def __init__(self, k: int = 5) -> None:
        self.k = k
        self.name = f"fixed{k}"

    def run(self, source, commit: str, levels: Levels) -> Verdict:
        ys = sorted(math.log(source.draw(commit)) for _ in range(self.k))
        med = ys[len(ys) // 2] if len(ys) % 2 else (ys[len(ys) // 2 - 1] + ys[len(ys) // 2]) / 2
        label = BAD if abs(med - levels.bad) < abs(med - levels.good) else GOOD
        return Verdict(commit, label, self.k, 0.0, False)


@dataclass(frozen=True)
class Step:
    index: int
    commit: str
    verdict: str
    samples: int
    forced: bool
    p_max_after: float


@dataclass
class SearchResult:
    culprit: str | None
    index: int | None                  # position in `commits` (1..n), None if no change
    confidence: float
    runs: int                          # every benchmark sample, calibration included
    calibration_runs: int
    tests: int
    stopped: str                       # "confident" | "budget" | "uncertain" | "no_change"
    posterior: list[float] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    confirmations: list = field(default_factory=list)   # queue checks + final checks (Confirmation)
    strategy_used: str = ""                            # "queue" | "queue+bisect" | "bisect"

    @property
    def queue_checks(self) -> int:
        return sum(1 for c in self.confirmations if getattr(c, "phase", "") == "queue")


def _normalize(p: Sequence[float]) -> list[float]:
    t = sum(p)
    return [x / t for x in p]


ERROR_GRID = (0.02, 0.05, 0.10, 0.20, 0.30, 0.40)      # how often a single test verdict may be wrong ...
ERROR_WEIGHTS = (0.30, 0.30, 0.20, 0.10, 0.06, 0.04)   # ... a priori mostly rare; the DATA moves this


@dataclass(frozen=True)
class Confirmation:
    """Parent vs suspect, measured in alternating pairs and decided by a paired SPRT.

    phase "queue": a top suspect from the LLM ranking checked directly (Accept / Reject)
    phase "check": the commit bisection converged on, checked before it is reported
    """
    commit: str
    parent: str
    pairs: int
    ratio: float          # suspect / parent, median of the paired ratios
    expected: float       # good -> bad ratio from calibration
    confirmed: bool       # True = ACCEPT (the jump is there), False = REJECT
    llr: float = 0.0      # final log-likelihood ratio  log P(pairs | jump) / P(pairs | no jump)
    forced: bool = False  # max_pairs reached without a decision (then: reject)
    phase: str = "check"
    rank: int | None = None   # position in the suspicion queue (phase "queue")
    prior: float | None = None


def _posterior(prior_log: list[float], agree: list[int], disagree: list[int], errors) -> list[float]:
    """P(culprit = j | verdicts) with the test error rate UNKNOWN: a mixture over `errors` (e, weight).

    Consistent verdicts -> the small error rates dominate (behaves like soft bisection with e ~ 0.05).
    Contradictory verdicts (the same commit called good AND bad) can only be explained by a large error
    rate -> the mixture moves there -> the posterior flattens -> more tests, instead of a false 95 %.
    """
    terms = []
    for e, wgt in errors:
        le, l1 = math.log(e), math.log(1 - e)
        terms.append([math.log(wgt) + pl + a * l1 + d * le for pl, a, d in zip(prior_log, agree, disagree)])
    per_j = []
    for j in range(len(prior_log)):
        m = max(t[j] for t in terms)
        per_j.append(m + math.log(sum(math.exp(t[j] - m) for t in terms)))
    m = max(per_j)
    post = [math.exp(x - m) for x in per_j]
    return _normalize(post)


def pair_sprt(source, parent: str, commit: str, expected_log: float, sigma: float, *, alpha: float = 0.01,
              beta: float = 0.05, min_pairs: int = 2, max_pairs: int | None = None, cap_factor: float = 2 / 3,
              phase: str = "check", start_llr: float = 0.0, pairs_before: int = 0) -> Confirmation:
    """Is `commit` the culprit? Paired SPRT on  d = log(time(commit)) - log(time(parent)).

        H1 (culprit):     d ~ N(D, s^2)    D = calibrated log change good -> bad (sign: slower / faster)
        H0 (not culprit): d ~ N(0, s^2)    s = sqrt(2) * per-run noise from calibration
        per pair  LLR += (2 d D - D^2) / (2 s^2)     d clipped to [0, D], step capped (robust, like sprt.SPRT)
        LLR >= log((1 - beta) / alpha)  -> ACCEPT  (alpha = 1 %: a wrong culprit is the costly error)
        LLR <= log(beta / (1 - alpha))  -> REJECT
        otherwise                       -> CONTINUE: one more pair (P C, then C P, ...: drift cancels per pair)
    No decision after max_pairs -> REJECT (forced): never accept without the evidence.
    max_pairs None: ~2.5x the pairs a clean case needs (one pair moves the LLR by at most D^2 / (2 s^2)),
    between 12 and 40 - a weak change on a noisy machine gets more pairs, a clear one stops at 2.
    """
    D = abs(expected_log)
    sign = 1.0 if expected_log >= 0 else -1.0
    s2 = 2 * max(sigma, 0.01) ** 2
    upper, lower = math.log((1 - beta) / alpha), math.log(beta / (1 - alpha))
    cap = cap_factor * min(upper, -lower)
    if max_pairs is None:
        step = max(D * D / (2 * s2), 1e-6)
        max_pairs = int(min(max(math.ceil(2.5 * upper / min(step, cap)), 12), 40))
    llr, ds, decision = start_llr, [], None          # start_llr: a previous, undecided check of the same pair
    for i in range(max_pairs):
        if i % 2 == 0:
            p = source.draw(parent); c = source.draw(commit)
        else:
            c = source.draw(commit); p = source.draw(parent)
        d = sign * (math.log(c) - math.log(p))
        ds.append(d)
        dc = min(max(d, 0.0), D)
        llr += min(max((2 * dc * D - D * D) / (2 * s2), -cap), cap)
        if len(ds) + pairs_before >= min_pairs:
            if llr >= upper:
                decision = True
                break
            if llr <= lower:
                decision = False
                break
    forced = decision is None
    ratios = sorted(math.exp(sign * x) for x in ds)
    return Confirmation(commit, parent, len(ds) + pairs_before, ratios[len(ratios) // 2], math.exp(expected_log),
                        bool(decision), llr, forced, phase)


def confirm_boundary(source, parent: str, commit: str, expected_log: float, *, sigma: float = 0.08,
                     alpha: float = 0.05, **kw) -> Confirmation:
    """The final check after bisection: the same paired SPRT at alpha 5 %."""
    return pair_sprt(source, parent, commit, expected_log, sigma, alpha=alpha, **kw)


def localize(source, commits: Sequence[str], prior: Sequence[float] | None = None, *, tester=None,
             error: float | str = "auto", update: str = "soft", confidence: float = 0.95, max_tests: int = 40,
             calibration: dict | None = None, on_step=None, confirm: bool = True, max_rejections: int = 3,
             anchor: bool = True, strategy: str = "hybrid", queue_size: int = 5) -> SearchResult:
    """commits = [good, c1, ..., cn]; prior over c1..cn (None = uniform). Returns the culprit estimate.

    strategy  "hybrid" (default): QUEUE first - the `queue_size` most suspicious commits of the prior (LLM
              ranking), each checked directly with a paired SPRT against its parent: Accept -> culprit,
              Reject -> next suspect. All rejected -> probabilistic BISECTION over the rest (rejected
              suspects keep their evidence). A good ranking finds the culprit in a few checks; a bad one
              costs at most `queue_size` checks extra.
              "queue": only the queue, through every commit in suspicion order (no bisection).
              "bisect": only bisection (the method before the queue was added).

    error   "auto" (default): the test error rate is learned from the verdicts (mixture over ERROR_GRID);
            a number: fixed soft-bisection error rate (the original method); update="hard": e = 0.
    anchor  before each test, measure good and bad once more and use the recent levels (drift on a laptop
            moves every commit: compared with levels from minutes ago, a good commit can look bad).
    confirm before naming a culprit, measure it against its parent in alternating pairs. No jump ->
            that commit is pushed down and the search goes on; after `max_rejections` failed
            confirmations it stops with stopped="uncertain" instead of guessing.
    """
    n = len(commits) - 1
    if n < 1:
        raise ValueError("need good plus at least one candidate")
    tester = tester or SPRTTester()
    if prior is None:
        base = [1.0 / n] * n
    else:
        if len(prior) != n:
            raise ValueError(f"prior has {len(prior)} entries for {n} candidates")
        base = _normalize([max(float(x), 1e-12) for x in prior])
    if update not in ("soft", "hard"):
        raise ValueError("update must be 'soft' or 'hard'")
    if update == "hard":
        errors = [(1e-9, 1.0)]
    elif error == "auto":
        errors = list(zip(ERROR_GRID, ERROR_WEIGHTS))
    else:
        errors = [(float(error), 1.0)]
    prior_log = [math.log(p) for p in base]
    agree, disagree = [0] * n, [0] * n
    post = list(base)

    runs0 = source.runs
    cal = calibrate(source, commits[0], commits[-1], **(calibration or {}))
    cal_runs = source.runs - runs0
    if on_step:
        on_step(cal, post)
    if not cal.changed:
        return SearchResult(None, None, 0.0, source.runs - runs0, cal_runs, 0, "no_change", post, [])
    if strategy not in ("hybrid", "queue", "bisect"):
        raise ValueError("strategy must be 'hybrid', 'queue' or 'bisect'")

    expected_log = cal.levels.bad - cal.levels.good
    queue_checks: list[Confirmation] = []
    if strategy in ("hybrid", "queue"):
        order = sorted(range(n), key=lambda i: (-base[i], -i))         # most suspicious first; ties: later
        if strategy == "hybrid":                                       # a flat prior has no "top suspects"
            order = [j for j in order[:queue_size] if base[j] > 1.5 / n]
        for rank, j in enumerate(order, start=1):
            cf = pair_sprt(source, commits[j], commits[j + 1], expected_log, cal.levels.sigma, phase="queue")
            cf = Confirmation(**{**cf.__dict__, "rank": rank, "prior": base[j]})
            queue_checks.append(cf)
            prior_log[j] += cf.llr                                     # Bayes: P(pairs | j) / P(pairs | not j)
            post = _posterior(prior_log, agree, disagree, errors)
            if on_step:
                on_step(cf, post)
            if cf.confirmed:                                           # ACCEPT
                res = SearchResult(commits[j + 1], j + 1, post[j], source.runs - runs0, cal_runs, 0, "confident",
                                   post, [], list(queue_checks))
                res.strategy_used = "queue"
                return res
        if strategy == "queue":                                        # every commit rejected
            j = max(range(n), key=lambda i: post[i])
            res = SearchResult(commits[j + 1], j + 1, post[j], source.runs - runs0, cal_runs, 0, "uncertain",
                               post, [], list(queue_checks))
            res.strategy_used = "queue"
            return res

    levels = cal.levels
    ref_good, ref_bad = list(cal.good_samples), list(cal.bad_samples)
    steps: list[Step] = []
    confirmations: list[Confirmation] = []
    pending: dict[int, Confirmation] = {}
    rejected = 0
    stopped = "budget"
    while len(steps) < max_tests and n > 1:
        if max(post) >= confidence:
            j = max(range(n), key=lambda i: post[i])
            if not confirm:
                stopped = "confident"
                break
            parent = commits[j]                      # commits[0] = good for the first candidate
            # bisection already points here: confirmation at alpha 5 % (the queue, checking suspects with
            # only the ranking behind them, uses 1 %)
            prev = pending.get(j)
            cf = confirm_boundary(source, parent, commits[j + 1], levels.bad - levels.good, sigma=cal.levels.sigma,
                                  start_llr=prev.llr if prev else 0.0, pairs_before=prev.pairs if prev else 0)
            confirmations.append(cf)
            if on_step:
                on_step(cf, post)
            if cf.confirmed:
                stopped = "confident"
                break
            rejected += 1
            if cf.forced and cf.llr > 0:          # undecided but leaning "jump": keep the evidence, measure more
                pending[j] = cf
            else:
                pending.pop(j, None)
                prior_log[j] += min(cf.llr, math.log(0.02))   # measured directly: no jump here
            post = _posterior(prior_log, agree, disagree, errors)
            if rejected >= max_rejections:
                stopped = "uncertain"
                break
            continue
        # weighted median over testable points m = 1..n-1 (cn is bad by calibration)
        cum, best, best_gap = 0.0, 1, 2.0
        for m in range(1, n):
            cum += post[m - 1]
            gap = abs(cum - 0.5)
            if gap < best_gap - 1e-12:
                best, best_gap = m, gap
        m = best
        if anchor:                                   # fresh good / bad levels against drift: one reference
            if len(steps) % 2 == 0:                  # run per test, good and bad taking turns
                ref_good.append(source.draw(commits[0]))
            else:
                ref_bad.append(source.draw(commits[-1]))
            w = max(6, len(cal.good_samples))
            fresh = estimate_levels(ref_good[-w:], ref_bad[-w:])
            levels = Levels(fresh.good, fresh.bad, max(fresh.sigma, cal.levels.sigma), fresh.n_good, fresh.n_bad)
        v = tester.run(source, commits[m], levels)
        bad = v.label == BAD
        for j in range(n):
            if (j + 1 <= m) == bad:
                agree[j] += 1
            else:
                disagree[j] += 1
        post = _posterior(prior_log, agree, disagree, errors)
        steps.append(Step(m, commits[m], v.label, v.samples, v.forced, max(post)))
        if on_step:
            on_step(steps[-1], post)
    else:
        if n <= 1:
            stopped = "confident"

    j = max(range(n), key=lambda i: post[i])
    culprit = commits[j + 1]
    if stopped == "budget" and confirm and max(post) >= confidence:
        stopped = "confident"
    res = SearchResult(culprit, j + 1, post[j], source.runs - runs0, cal_runs, len(steps), stopped, post, steps,
                       queue_checks + confirmations)
    res.strategy_used = "queue+bisect" if queue_checks else "bisect"
    return res
