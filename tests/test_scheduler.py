"""Step 6 scheduler on simulated 20-commit windows with known culprits."""

import math
import random
import statistics

import pytest

from perfhound.search import FixedTester, SPRTTester, localize

N = 20


class Window:
    """good = c0; commits before `culprit` run at 1.0 x base, from the culprit on at `ratio` x base."""

    def __init__(self, culprit, ratio=0.6, sigma=0.08, spike_p=0.0, seed=0):
        self.commits = [f"c{i}" for i in range(N + 1)]
        self.mean = {c: (0.025 * (ratio if i >= culprit else 1.0)) for i, c in enumerate(self.commits)}
        self.sigma, self.spike_p = sigma, spike_p
        self.rng = random.Random(seed)
        self.runs = 0

    def draw(self, c):
        self.runs += 1
        x = self.mean[c] * math.exp(self.rng.gauss(0, self.sigma))
        return x * 3 if self.rng.random() < self.spike_p else x


def prior_on(target, mass=0.6):
    rest = (1 - mass) / (N - 1)
    return [mass if j + 1 == target else rest for j in range(N)]


def run(kind, *, trials=300, ratio=0.6, spike_p=0.0, tester=None, update="soft"):
    hits, runs, tests = 0, [], []
    for t in range(trials):
        rng = random.Random(1000 + t)
        k = rng.randint(1, N)
        w = Window(k, ratio=ratio, spike_p=spike_p, seed=t)
        prior = {"uniform": None, "right": prior_on(k), "wrong": prior_on(N + 1 - k if N + 1 - k != k else (k % N) + 1)}[kind]
        r = localize(w, w.commits, prior, tester=tester, update=update)
        hits += r.index == k
        runs.append(r.runs)
        tests.append(r.tests)
    return hits / trials, statistics.mean(runs), statistics.mean(tests)


def test_uniform_prior_behaves_like_bisection():
    acc, runs, tests = run("uniform")
    assert acc >= 0.95
    assert 4 <= tests <= 8                       # log2(20) = 4.3, + confirmation tests near the end


def test_good_prior_saves_runs_and_wrong_prior_costs_only_runs():
    acc_u, runs_u, _ = run("uniform")
    acc_r, runs_r, tests_r = run("right")
    acc_w, runs_w, _ = run("wrong")
    assert acc_r >= 0.95 and acc_w >= 0.90       # a wrong prior must not make it wrong ...
    assert runs_r < runs_u < runs_w              # ... it only costs runs
    assert tests_r <= 3


def test_noise_and_spikes_soft_beats_hard():
    acc_soft, _, _ = run("uniform", ratio=0.85, spike_p=0.1)
    acc_hard, _, _ = run("uniform", ratio=0.85, spike_p=0.1, tester=FixedTester(1), update="hard")
    assert acc_soft >= 0.75                      # measured 0.81; misses are mostly "no change" calls
    assert acc_soft > acc_hard + 0.3             # git-bisect-style single runs fall apart (0.33)


def test_honest_cost_on_easy_cases():
    """Big clean change: plain bisection with ONE run per step is cheap and correct. We pay for robustness
    (>= 2 samples per test + confirmation tests); only a good prior brings us level. Keep this visible."""
    _, runs_bisect1, _ = run("uniform", tester=FixedTester(1), update="hard")
    _, runs_uniform, _ = run("uniform")
    _, runs_right, _ = run("right")
    assert runs_bisect1 < runs_uniform and runs_right <= runs_bisect1 + 1


def test_no_change_is_reported_not_guessed():
    w = Window(culprit=N + 5)                    # culprit outside the window: no change at all
    r = localize(w, w.commits)
    assert r.stopped == "no_change" and r.culprit is None


def test_culprit_at_the_edges():
    for k in (1, N):
        w = Window(k, seed=k)
        assert localize(w, w.commits).index == k


def test_bad_arguments():
    w = Window(3)
    with pytest.raises(ValueError):
        localize(w, w.commits, [1.0] * 5)
    with pytest.raises(ValueError):
        localize(w, w.commits, update="maybe")


# -- robustness on a laptop: noise close to the effect, drift (networkx on Windows: confident and WRONG) -----

from perfhound.search.scheduler import _posterior, confirm_boundary


class DriftWindow:
    """n commits, small change (18 %), 12 % noise and a slow random-walk drift of the whole machine."""

    def __init__(self, n, culprit, ratio=1.18, sigma=0.12, drift=0.01, seed=0):
        self.commits = [f"c{i}" for i in range(n + 1)]
        self.k, self.ratio, self.sigma, self.drift = culprit, ratio, sigma, drift
        self.rng = random.Random(seed)
        self.level = 0.0
        self.runs = 0

    def draw(self, c):
        self.runs += 1
        self.level += self.rng.gauss(0, self.drift)
        base = 0.005 * (self.ratio if int(c[1:]) >= self.k else 1.0)
        return base * math.exp(self.rng.gauss(0, self.sigma) + self.level)


def _laptop(trials=40, n=60, **kw):
    right = wrong = 0
    for t in range(trials):
        k = random.Random(700 + t).randint(1, n)
        w = DriftWindow(n, k, seed=t)
        r = localize(w, w.commits, **kw)
        right += r.index == k and r.stopped == "confident"
        wrong += r.index != k and r.stopped == "confident" and r.culprit is not None
    return right / trials, wrong / trials


def test_noise_and_drift_old_method_is_confidently_wrong_new_one_is_not():
    """Measured (40 windows, 60 commits, 12 % noise + drift, 18 % change): the old fixed-error search names a
    WRONG culprit 'confidently' in 30 % of runs (55 % right). Learned error rate + fresh good/bad levels +
    paired-SPRT parent check: 0 % wrong, 52 % right - the difference becomes "uncertain", never a wrong answer."""
    old_right, old_wrong = _laptop(error=0.05, confirm=False, anchor=False, strategy="bisect")
    new_right, new_wrong = _laptop(strategy="bisect")
    assert old_wrong >= 0.12
    assert new_wrong <= 0.06 and new_wrong < old_wrong / 3
    assert new_right >= old_right - 0.1


def test_contradictory_verdicts_flatten_the_posterior():
    """8 verdicts; the best commit fits 6 of them, the others 4. With e fixed at 5 % that already reads as
    'certain'; with the error rate learned, 2 misfits out of 8 mean the tests are unreliable -> not certain."""
    n = 10
    flat = [math.log(1 / n)] * n
    agree = [6 if j == 3 else 4 for j in range(n)]
    disagree = [8 - a for a in agree]
    fixed = max(_posterior(flat, agree, disagree, [(0.05, 1.0)]))
    errors = [(0.02, 0.3), (0.05, 0.3), (0.1, 0.2), (0.2, 0.1), (0.3, 0.06), (0.4, 0.04)]
    learned = max(_posterior(flat, agree, disagree, errors))
    assert fixed > 0.95 and learned < 0.95 and learned < fixed
    consistent = max(_posterior(flat, [8 if j == 3 else 4 for j in range(n)], [0 if j == 3 else 4 for j in range(n)], errors))
    assert consistent > 0.99                    # clean evidence is still decisive


def test_parent_check_accepts_a_real_jump_and_rejects_a_flat_pair():
    w = DriftWindow(10, 5, ratio=1.2, sigma=0.08, drift=0.0, seed=1)
    assert confirm_boundary(w, "c4", "c5", math.log(1.2)).confirmed
    assert not confirm_boundary(w, "c5", "c6", math.log(1.2)).confirmed
    w2 = DriftWindow(10, 5, ratio=1 / 1.2, sigma=0.08, drift=0.0, seed=2)            # speed-ups too
    assert confirm_boundary(w2, "c4", "c5", math.log(1 / 1.2)).confirmed


# -- the suspicion QUEUE (hybrid strategy): top suspects checked parent vs suspect, then bisection -----------

from perfhound.search.scheduler import pair_sprt


def test_pair_sprt_accepts_the_culprit_and_rejects_a_flat_pair():
    w = DriftWindow(10, 5, ratio=1.3, sigma=0.08, drift=0.0, seed=3)
    acc = pair_sprt(w, "c4", "c5", math.log(1.3), 0.08)
    rej = pair_sprt(w, "c6", "c7", math.log(1.3), 0.08)
    assert acc.confirmed and acc.llr >= math.log(0.95 / 0.01) and not acc.forced
    assert not rej.confirmed and rej.llr <= math.log(0.05 / 0.99)
    assert 2 <= acc.pairs <= 12 and 2 <= rej.pairs <= 12


def test_hybrid_accepts_a_right_top_suspect_from_the_queue():
    hits = queue_only = 0
    for t in range(30):
        k = random.Random(t).randint(1, N)
        w = Window(k, ratio=0.6, seed=t)
        r = localize(w, w.commits, prior_on(k))
        hits += r.index == k
        queue_only += r.strategy_used == "queue" and r.tests == 0
    assert hits == 30 and queue_only >= 28            # found by suspect #1, no bisection needed


def test_hybrid_falls_back_to_bisection_when_the_ranking_is_wrong():
    hits = 0
    for t in range(30):
        k = random.Random(t).randint(1, N)
        wrong = N + 1 - k if N + 1 - k != k else (k % N) + 1
        w = Window(k, ratio=0.6, seed=t)
        r = localize(w, w.commits, prior_on(wrong))
        hits += r.index == k
        assert r.queue_checks <= 5
        assert r.strategy_used in ("queue+bisect", "queue")
    assert hits >= 28


def test_queue_only_walks_the_ranking_and_bisect_only_skips_it():
    k = 7
    w = Window(k, ratio=0.6, seed=1)
    r = localize(w, w.commits, prior_on(k), strategy="bisect")
    assert r.queue_checks == 0 and r.index == k
    w = Window(k, ratio=0.6, seed=1)
    r = localize(w, w.commits, prior_on(k), strategy="queue")
    assert r.strategy_used == "queue" and r.index == k and r.tests == 0


# -- queue policy of 11/2026: reuse queue samples, cheaper rejects, cost-based queue-or-bisect ----------------

from perfhound.search.scheduler import QueueCost, _level_verdict
from perfhound.search.sprt import Levels

OLD_QUEUE = dict(switching="fixed", queue_beta=0.05, reuse_queue=False)


def test_level_verdict_decides_only_on_clear_samples():
    lv = Levels(math.log(0.010), math.log(0.013), 0.05, 10, 10)
    assert _level_verdict([0.0100, 0.0101, 0.0099], lv) == "good"
    assert _level_verdict([0.0130, 0.0131, 0.0129], lv) == "bad"
    assert _level_verdict([0.0114, 0.0115], lv) is None          # halfway: no verdict, nothing is counted
    assert _level_verdict([0.0100], lv) is None                   # one sample is never enough


def test_cheap_reject_keeps_the_accept_side():
    w = DriftWindow(10, 5, ratio=1.3, sigma=0.08, drift=0.0, seed=3)
    cap = 2 / 3 * min(math.log(0.95 / 0.01), -math.log(0.05 / 0.99))
    rej = pair_sprt(w, "c6", "c7", math.log(1.3), 0.08, beta=0.2, cap=cap)
    acc = pair_sprt(w, "c4", "c5", math.log(1.3), 0.08, beta=0.2, cap=cap)
    assert not rej.confirmed and rej.pairs == 2
    assert acc.confirmed and acc.llr >= math.log(0.8 / 0.01)
    assert len(acc.parent_times) == len(acc.commit_times) == acc.pairs


def test_cost_rule_skips_the_queue_for_a_flat_prior_and_checks_a_confident_one():
    for t in range(10):
        k = random.Random(t).randint(1, N)
        w = Window(k, ratio=0.6, seed=t)
        assert localize(w, w.commits).queue_checks == 0
        w = Window(k, ratio=0.6, seed=t)
        r = localize(w, w.commits, prior_on(k))
        assert r.queue_checks >= 1 and r.index == k


def test_cost_rule_rejects_unknown_policy():
    w = Window(5, seed=0)
    with pytest.raises(ValueError):
        localize(w, w.commits, prior_on(5), switching="sometimes")


def test_new_queue_policy_costs_fewer_runs_than_the_old_one_on_a_wrong_ranking():
    old, new, hits = [], [], 0
    for t in range(40):
        k = random.Random(t).randint(1, N)
        wrong = N + 1 - k if N + 1 - k != k else (k % N) + 1
        w = Window(k, ratio=0.75, seed=t)
        old.append(localize(w, w.commits, prior_on(wrong), **OLD_QUEUE).runs)
        w = Window(k, ratio=0.75, seed=t)
        r = localize(w, w.commits, prior_on(wrong))
        new.append(r.runs)
        hits += r.index == k
    assert hits >= 38
    assert statistics.mean(new) < statistics.mean(old)


def test_queue_cost_estimates_are_sane():
    lv = Levels(math.log(0.005), math.log(0.0059), 0.08, 10, 10)
    c = QueueCost.from_levels(lv, lv.bad - lv.good, anchor=True, alpha=0.01, beta=0.2,
                              cap=2 / 3 * min(math.log(0.95 / 0.01), -math.log(0.05 / 0.99)))
    assert c.reject_runs < c.accept_runs
    flat = [1 / 208] * 208
    assert not c.worth_checking(flat, 0)                       # 0.5 % is not worth a direct check
    peaked = [0.5] + [0.5 / 207] * 207
    assert c.worth_checking(peaked, 0)
