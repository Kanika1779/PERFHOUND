import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from perfhound.bench import (BenchmarkError, BenchmarkRunner, EnvManager, EnvSpec, infer_env, python_for_date,
                             ratio_ci, verdict)
from perfhound.bench.env import third_party, workload_imports
from perfhound.gateway.cases import BenchmarkSpec, RegressionCase
from perfhound.gateway.gitcmd import run_git

WORKLOAD = '''
import timeit
import statistics
from slowpkg.core import work

def setup():
    pass

def workload():
    """from a docstring: this line must not count as an import"""
    work()

runtimes = timeit.repeat(workload, number=2, repeat=10, setup=setup)
print("Mean:", statistics.mean(runtimes))
'''


def _commit(repo, delay, msg):
    (repo / "slowpkg").mkdir(exist_ok=True)
    (repo / "slowpkg" / "__init__.py").write_text("")
    (repo / "slowpkg" / "core.py").write_text(f"import time\n\ndef work():\n    time.sleep({delay})\n")
    run_git(repo, "add", "-A")
    run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)
    return run_git(repo, "rev-parse", "HEAD").stdout.strip()


@pytest.fixture
def slow_fast_repo(tmp_path):
    repo = tmp_path / "proj"
    repo.mkdir()
    run_git(repo, "init", "-q")
    slow = _commit(repo, 0.03, "slow")
    fast = _commit(repo, 0.003, "Speed up work")
    return repo, slow, fast


def make_case(repo, good, bad, workload=WORKLOAD):
    return RegressionCase(case_id="t:1", source="t", repo=str(repo), language="python", good=good, bad=bad,
                          direction="faster",
                          benchmark=BenchmarkSpec(name="workload", framework="script", workload=workload))


def test_runner_measures_the_commit_in_the_worktree(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast)
    with BenchmarkRunner(case, repo, sys.executable, inner_repeat=3, worktree_dir=tmp_path / "wt") as r:
        s = r.measure_interleaved(slow, fast, rounds=1)
        assert [len(s[slow]), len(s[fast])] == [2, 2]
        assert all(len(x.times) == 3 for x in s[slow])          # our repeat count, not the workload's 10
        assert min(x.value for x in s[slow]) > 0.02 and max(x.value for x in s[fast]) < 0.015   # per call (number=2)
        assert r.runs == 4 + 2                                  # + one warm-up per commit
    ratio, lo, hi = ratio_ci([x.value for x in s[slow]], [x.value for x in s[fast]])
    assert verdict(ratio, lo, hi) == "faster"
    assert run_git(repo, "status", "--porcelain").stdout == ""   # user's checkout untouched


def test_wrong_code_under_test_is_caught(slow_fast_repo, tmp_path):
    """If the package is imported from anywhere but the worktree (e.g. site-packages), the sample must fail."""
    import os
    import subprocess

    from perfhound.bench.runner import HARNESS

    repo, slow, _ = slow_fast_repo
    elsewhere = tmp_path / "elsewhere" / "slowpkg"
    elsewhere.mkdir(parents=True)
    (elsewhere / "__init__.py").write_text("")
    (elsewhere / "core.py").write_text("def work():\n    pass\n")
    wl = tmp_path / "w.py"
    wl.write_text(WORKLOAD)
    p = subprocess.run([sys.executable, str(HARNESS), "--workload", str(wl), "--repeat", "2",
                        "--expect-module", "slowpkg", "--expect-root", str(repo)],
                       env=dict(os.environ, PYTHONPATH=str(elsewhere.parent)), capture_output=True, text=True)
    assert p.returncode == 5 and "WRONG CODE UNDER TEST" in p.stderr


def test_unsupported_workload_format(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast, workload="from slowpkg.core import work\nwork()\n")
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt") as r:
        with pytest.raises(BenchmarkError, match="never called timeit.repeat"):
            r.run_once(slow)


def test_case_without_workload_is_rejected(slow_fast_repo):
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast, workload=None)
    with pytest.raises(BenchmarkError, match="no workload"):
        BenchmarkRunner(case, repo, sys.executable)


def test_env_inference():
    assert python_for_date(datetime(2016, 5, 1, tzinfo=timezone.utc)) == "3.8"          # before any 3.8 patch
    assert python_for_date(datetime(2019, 12, 20, tzinfo=timezone.utc)) == "3.8.1"
    assert python_for_date(datetime(2022, 8, 1, tzinfo=timezone.utc)) == "3.10.5"
    assert python_for_date(datetime(2023, 8, 15, tzinfo=timezone.utc)) == "3.11.4"      # dask-10428
    assert python_for_date(datetime(2026, 1, 1, tzinfo=timezone.utc)) == "3.12.8"
    mods = workload_imports(WORKLOAD + "\nimport numpy as np\nimport tlz\nfrom dask.array import ones\n")
    assert mods == ["timeit", "statistics", "slowpkg", "numpy", "tlz", "dask"]      # no "a" from the docstring
    assert third_party(mods, project="dask") == ["slowpkg", "numpy", "toolz"]
    case = RegressionCase(case_id="c", source="t", repo="https://github.com/dask/dask", language="python",
                          good="a" * 40, bad="b" * 40, metadata={"upstream_repo": "dask/dask"},
                          benchmark=BenchmarkSpec(name="workload", framework="script",
                                                  workload="import dask.bag as db\nimport numpy as np\nimport timeit\n"))
    spec = infer_env(case, datetime(2019, 10, 2, 12, 30, tzinfo=timezone.utc))
    assert spec.python == "3.8" and spec.requirements == ("dask[array,dataframe]", "numpy")
    assert spec.exclude_newer == "2019-10-02T12:30:00Z"


def test_env_override_and_existing_interpreter(tmp_path):
    case = RegressionCase(case_id="c", source="t", repo="r", language="python", good="a" * 40, bad="b" * 40,
                          benchmark=BenchmarkSpec(name="w", framework="script", workload="import x",
                                                  params={"python": sys.executable, "requirements": ["x==1"]}))
    spec = infer_env(case, datetime(2020, 1, 1, tzinfo=timezone.utc))
    assert spec.requirements == ("x==1",)
    assert EnvManager(tmp_path).python_for(spec) == Path(sys.executable)        # no venv built
    assert EnvSpec("3.9", ("a",), "x").key() != EnvSpec("3.9", ("b",), "x").key()


def test_ratio_ci_and_verdict():
    before = [1.0, 1.02, 0.98, 1.01, 0.99, 1.0]
    r, lo, hi = ratio_ci(before, [0.5, 0.51, 0.49, 0.5, 0.52, 0.5])
    assert verdict(r, lo, hi) == "faster" and lo <= r <= hi
    r, lo, hi = ratio_ci(before, [1.0, 1.01, 0.99, 1.02, 0.98, 1.0])
    assert verdict(r, lo, hi) == "unclear"
    r, lo, hi = ratio_ci(before, [1.3, 1.31, 1.29, 1.3, 1.32, 1.3])
    assert verdict(r, lo, hi) == "slower"


def test_workload_audit():
    from perfhound.bench import audit_workload

    assert audit_workload(WORKLOAD) == ("clean", [])
    assert audit_workload(None)[0] == "no_workload"
    assert audit_workload("def f(:\n")[0] == "syntax_error"
    body = "\n".join(f"    x{i} = {i}" for i in range(15))
    copied = f"# _primepi copied directly from the post-edit source file\ndef _primepi(n):\n{body}\n    return n\n" + WORKLOAD
    status, why = audit_workload(copied)
    assert status == "inlines_code" and "copied" in why and any("_primepi" in w for w in why)
    assert audit_workload("# a copy of the data\n" + WORKLOAD)[0] == "mentions_copy"


HOG = '''
import timeit
from slowpkg.core import work
def setup():
    global blob
    blob = [bytearray(10**6) for _ in range(2000)]     # ~2 GB: a symbolic blow-up in miniature
def workload():
    work()
timeit.repeat(workload, number=1, repeat=2, setup=setup)
'''
SPIN = '''
import timeit
from slowpkg.core import work
def setup():
    pass
def workload():
    while True:
        pass
timeit.repeat(workload, number=1, repeat=1, setup=setup)
'''


def test_memory_guard_kills_runaway_workload(slow_fast_repo, tmp_path):
    pytest.importorskip("psutil")
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast, workload=HOG)
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt", max_memory_mb=300, warmup=0) as r:
        with pytest.raises(BenchmarkError, match="more than 300 MB"):
            r.run_once(slow)


def test_timeout_kills_hung_workload(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast, workload=SPIN)
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt", timeout=2, warmup=0) as r:
        t0 = __import__("time").monotonic()
        with pytest.raises(BenchmarkError, match="timed out"):
            r.run_once(slow)
        assert __import__("time").monotonic() - t0 < 10


CACHED = '''
import timeit
from slowpkg.core import work
_cache = {}
def setup():
    pass                                    # "clears the cache" - but does not (like sympy-21455)
def workload():
    if "x" not in _cache:
        work()                              # only the first, cold repetition does the real work
        _cache["x"] = 1
timeit.repeat(workload, number=1, repeat=5, setup=setup)
'''


def test_default_stat_mean_sees_cold_cost_that_median_hides(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    case = make_case(repo, slow, fast, workload=CACHED)
    with BenchmarkRunner(case, repo, sys.executable, inner_repeat=5, worktree_dir=tmp_path / "wt") as r:
        s = r.run_once(slow)
    assert s.times[0] > 0.02 and max(s.times[1:]) < 0.005      # cold first, then cache hits
    assert s.value == pytest.approx(sum(s.times) / 5)          # default statistic = mean
    assert __import__("statistics").median(s.times) < 0.005    # what the old median recorded


TRACE_WORKLOAD = '''
import timeit
from slowpkg.core import work
from slowpkg import setup_only

def setup():
    setup_only.build()          # runs in setup: NOT part of what is timed

def workload():
    work()

timeit.repeat(workload, number=1, repeat=3, setup=setup)
'''


def test_trace_files_reports_the_code_the_timed_statement_runs(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    (repo / "slowpkg" / "setup_only.py").write_text("def build():\n    return [1, 2, 3]\n")
    (repo / "slowpkg" / "unused.py").write_text("def never():\n    return 0\n")
    run_git(repo, "add", "-A")
    run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "helpers")
    head = run_git(repo, "rev-parse", "HEAD").stdout.strip()
    case = make_case(repo, slow, head, workload=TRACE_WORKLOAD)
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt") as r:
        files = r.trace_files(head)
    assert files == {"slowpkg/core.py"}          # not setup_only.py (setup), not unused.py, not the stdlib


@pytest.mark.skipif(sys.platform == "win32",
                    reason="Windows process start-up varies by 20-40 ms (antivirus, Smart App Control), more than the "
                           "27 ms this test needs to see; short command benchmarks there should print their own "
                           "timing (metric: regex), like examples/networkx_command.yaml")
def test_command_wall_time_is_exact_not_rounded_to_the_guard_poll(slow_fast_repo, tmp_path):
    """30 ms vs 3 ms commands must measure ~30 ms and ~3 ms, not both ~50 ms (the guard polls every 50 ms)."""
    repo, slow, fast = slow_fast_repo
    case = RegressionCase(case_id="t:cmd", source="t", repo=str(repo), language="python", good=slow, bad=fast,
                          direction="faster",
                          benchmark=BenchmarkSpec(name="cmd", framework="command",
                                                  command='python -c "from slowpkg.core import work; work(); print(7)"'))
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt", warmup=0) as r:
        slow_t, fast_t = [], []
        for _ in range(4):                        # interleaved: machine drift hits both commits alike
            slow_t.append(r.run_once(slow).value)
            fast_t.append(r.run_once(fast).value)
    # the 27 ms sleep difference is seen. Polled at 50 ms, Linux read both as ~52 ms (diff ~0). The upper bound
    # is loose on purpose: on Windows process start-up and antivirus scans add tens of ms (seen: 52 ms diff).
    assert 0.015 < min(slow_t) - min(fast_t) < 0.12


def test_command_metric_regex_still_reads_the_command_output(slow_fast_repo, tmp_path):
    repo, slow, fast = slow_fast_repo
    case = RegressionCase(case_id="t:rx", source="t", repo=str(repo), language="python", good=slow, bad=fast,
                          direction="faster",
                          benchmark=BenchmarkSpec(name="cmd", framework="command", command='python -c "print(\'took 4.5 s\')"',
                                                  metric={"type": "regex", "pattern": r"took ([0-9.]+)"}))
    with BenchmarkRunner(case, repo, sys.executable, worktree_dir=tmp_path / "wt", warmup=0) as r:
        assert r.run_once(slow).value == 4.5
