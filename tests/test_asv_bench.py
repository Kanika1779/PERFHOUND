"""scripts/asv_bench.py: run one asv-style benchmark, matching parameters the way asv-runner prints them."""

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "asv_bench.py"

BENCH = '''
import math

class FrameOps:
    params = [["mean", "skew"], ["float", "Int64"], [0, None]]
    param_names = ["op", "dtype", "axis"]
    calls = 0

    def setup(self, op, dtype, axis):
        self.data = list(range(2000)) if dtype == "float" else list(range(20000))
        self.op = op

    def time_op(self, op, dtype, axis):
        return sum(self.data)


class Types:
    params = [int, float]
    param_names = ["kind"]

    def setup(self, kind):
        self.kind = kind

    def time_make(self, kind):
        return self.kind(3)


def time_plain():
    return sum(range(100))
'''


@pytest.fixture
def bench_dir(tmp_path):
    pkg = tmp_path / "benchmarks"
    (pkg / "tslibs").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "tslibs" / "__init__.py").write_text("")
    (pkg / "stat_ops.py").write_text(BENCH)
    (pkg / "tslibs" / "period.py").write_text(BENCH)
    return tmp_path


def _run(bench_dir, name, params, repeat="2", min_time="0.005"):
    return subprocess.run([sys.executable, str(SCRIPT), "--bench-dir", str(bench_dir), "--name", name, "--params", params,
                           "--repeat", repeat, "--min-time", min_time], capture_output=True, text=True, timeout=120)


def _took(p):
    return float(p.stdout.strip().splitlines()[-1].split()[1])


def test_runs_a_parametrized_benchmark_and_prints_took(bench_dir):
    p = _run(bench_dir, "stat_ops.FrameOps.time_op", "op='skew', dtype='Int64', axis=None")
    assert p.returncode == 0, p.stderr
    assert 0 < _took(p) < 0.05


def test_bigger_parameter_is_slower(bench_dir):
    # 10x the data; repeated and long enough that a laptop CPU ramping up its clock cannot hide it (seen on Windows)
    small = _took(_run(bench_dir, "stat_ops.FrameOps.time_op", "op='mean', dtype='float', axis=0", "5", "0.03"))
    big = _took(_run(bench_dir, "stat_ops.FrameOps.time_op", "op='mean', dtype='Int64', axis=0", "5", "0.03"))
    assert big > small * 3


def test_nested_module_and_class_valued_params(bench_dir):
    p = _run(bench_dir, "tslibs.period.Types.time_make", "kind=<class 'float'>")
    assert p.returncode == 0, p.stderr
    assert _run(bench_dir, "tslibs.period.time_plain", "").returncode == 0


def test_unknown_parameter_value_is_an_error_not_a_guess(bench_dir):
    p = _run(bench_dir, "stat_ops.FrameOps.time_op", "op='median', dtype='Int64', axis=None")
    assert p.returncode != 0 and "not one of" in (p.stdout + p.stderr)
