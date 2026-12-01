"""Benchmark Runner: measure a case's benchmark at any commit.

One SAMPLE = one fresh Python process that runs the workload `inner_repeat` times;
its value is the MEAN per-call time of those repetitions (see STATS for why not the median). Fresh processes make
samples close to independent (what SPRT assumes); the median inside a process
damps one-off hiccups (GC, a background app waking up).

    runner.measure_interleaved(a, b, rounds)   A B B A  A B B A ...
Interleaving cancels slow drift (thermal throttling, battery saver, other apps) that
would otherwise look like a performance change between two back-to-back blocks.

Each commit gets its own worktree (kept warm, up to max_worktrees), and one discarded
warm-up run (compiles .pyc files, fills OS caches). Threads for numeric libraries are
pinned to 1 by default (less noise; same setting for every commit).
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

from ..gateway.cases import RegressionCase
from ..gateway.worktree import WorktreeManager
from .env import project_name, workload_imports

HARNESS = Path(__file__).with_name("harness.py")
MARK = "@@PERFHOUND@@"
THREAD_VARS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")


def default_memory_limit_mb() -> int | None:
    """40 % of physical RAM (needs psutil; without it there is no memory guard - only the timeout)."""
    try:
        import psutil

        return int(psutil.virtual_memory().total * 0.4 / 2**20)
    except ImportError:
        return None


def _tree_rss_mb(pid: int) -> float:
    try:
        import psutil

        p = psutil.Process(pid)
        return sum(q.memory_info().rss for q in [p, *p.children(recursive=True)]) / 2**20
    except Exception:
        return 0.0


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        import psutil

        for q in psutil.Process(proc.pid).children(recursive=True):
            q.kill()
    except Exception:
        pass
    proc.kill()
    proc.wait()


_WALL_MARK = "__PERFHOUND_WALL__ "
# runs argv[1] through the shell, waits for it (no polling: exact end time), prints its wall time last
_TIMER = ("import subprocess, sys, time\n"
          "t = time.perf_counter()\n"
          "code = subprocess.call(sys.argv[1], shell=True)\n"
          "dt = time.perf_counter() - t\n"
          "sys.stdout.flush()\n"
          f"print({_WALL_MARK!r} + repr(dt), flush=True)\n"
          "sys.exit(code)\n")


def read_metric(metric: dict, stdout: str, wall: float) -> float:
    """One sample's number: wall time of the command, a regex capture, or a key of the last JSON line."""
    import re

    kind = metric.get("type", "wall_time")
    if kind == "wall_time":
        return wall
    if kind == "regex":
        found = re.findall(metric["pattern"], stdout)
        if not found:
            raise BenchmarkError(f"metric pattern {metric['pattern']!r} not found in the output:\n{stdout.strip()[-500:]}")
        return float(found[-1])
    if kind == "json":
        for line in reversed(stdout.strip().splitlines()):
            try:
                data = json.loads(line)
            except ValueError:
                continue
            for part in str(metric["key"]).split("."):
                data = data[part] if isinstance(data, dict) and part in data else None
            if isinstance(data, (int, float)):
                return float(data)
        raise BenchmarkError(f"no JSON line with key {metric['key']!r} in the output:\n{stdout.strip()[-500:]}")
    raise BenchmarkError(f"unknown metric type {kind!r}")


# How one process's repetitions become ONE sample value.
#   mean   (default) - SWE-fficiency's own definition (mean of timeit.repeat). Includes the first, COLD
#                      repetition: workloads whose later repetitions hit a cache (sympy @cacheit when the
#                      workload's cache-clearing does not work, e.g. sympy-21455: 0.6 us warm) are measured
#                      by their real cost, not by a cache lookup.
#   median            - damps one-off hiccups but measured cache hits on such workloads (found 2026-10-05).
#   first             - the cold repetition only.
STATS = {"mean": statistics.mean, "median": statistics.median, "first": lambda v: v[0], "min": min}


class BenchmarkError(RuntimeError):
    pass


@dataclass
class Sample:
    commit: str
    value: float                      # seconds per call (runner.stat of the process's repetitions; default mean)
    times: list[float] = field(default_factory=list)
    wall: float = 0.0                 # seconds the whole process took
    python: str = ""


class BenchmarkRunner:
    def __init__(self, case: RegressionCase, repo: str | Path, python: str | Path, *, inner_repeat: int = 5,
                 timeout: float = 900, warmup: int = 1, max_worktrees: int = 4, pin_threads: bool = True,
                 worktree_dir: str | Path | None = None, log=None, max_memory_mb: int | None = -1,
                 stat: str = "mean") -> None:
        b = case.benchmark
        if b is None:
            raise BenchmarkError(f"case has no benchmark ({case.case_id})")
        if b.framework == "script" and not b.workload:
            raise BenchmarkError(f"case has no workload to run ({case.case_id})")
        if b.framework == "command" and not b.command:
            raise BenchmarkError(f"command benchmark without a command ({case.case_id})")
        if b.framework not in ("script", "command"):
            raise BenchmarkError(f"framework {b.framework!r} not supported yet ('script' or 'command')")
        self.framework = b.framework
        if stat not in STATS:
            raise BenchmarkError(f"stat must be one of {sorted(STATS)}")
        self.stat = stat
        self.case = case
        self.repo = Path(repo)
        self.python = str(python)
        self.inner_repeat = inner_repeat
        self.timeout = timeout
        self.warmup = warmup
        self.max_worktrees = max_worktrees
        self.pin_threads = pin_threads
        self.worktree_dir = worktree_dir
        self.log = log or (lambda msg: None)
        self.max_memory_mb = default_memory_limit_mb() if max_memory_mb == -1 else max_memory_mb
        self._tmp = tempfile.TemporaryDirectory(prefix="perfhound-bench-")
        self.workload_path = Path(self._tmp.name) / "workload.py"
        if b.workload:
            self.workload_path.write_text(b.workload, encoding="utf-8")
        self._setup_done: set[str] = set()
        self.module = b.params.get("module")      # else: found per worktree by _import_root
        self._trees: OrderedDict[str, WorktreeManager] = OrderedDict()
        self._warm: set[str] = set()
        self.runs = 0
        self.seconds = {"checkout": 0.0, "warmup": 0.0, "samples": 0.0}

    # -- worktrees --------------------------------------------------------------------------
    def _tree(self, commit: str) -> Path:
        if commit in self._trees:
            self._trees.move_to_end(commit)
            return self._trees[commit].path
        if len(self._trees) >= self.max_worktrees:
            evicted, old = self._trees.popitem(last=False)
            old.close()
            self._warm.discard(evicted)      # a fresh checkout has no .pyc files: warm it up again
            self._setup_done.discard(evicted)
        t0 = time.perf_counter()
        wt = WorktreeManager(self.repo, base_dir=self.worktree_dir)
        path = wt.checkout(commit)
        dt = time.perf_counter() - t0
        self.seconds["checkout"] += dt
        self.log(f"    checkout {commit[:10]}: {dt:.1f} s")
        self._trees[commit] = wt
        return path

    def _import_root(self, tree: Path) -> tuple[Path, str | None]:
        """Folder to put on PYTHONPATH, and the project package the workload must import from it."""
        candidates = [self.module] if self.module else workload_imports(self.case.benchmark.workload)
        candidates = [c for c in candidates if c] + [project_name(self.case)]
        for base in (tree, tree / "src"):
            for mod in candidates:
                if (base / mod / "__init__.py").exists() or (base / f"{mod}.py").exists():
                    return base, mod
        return tree, None

    # -- running ----------------------------------------------------------------------------
    def run_once(self, commit: str) -> Sample:
        tree = self._tree(commit)
        if self.framework == "command":
            return self._run_command_sample(commit, tree)
        root, module = self._import_root(tree)
        if commit not in self._warm:
            t0 = time.perf_counter()
            for _ in range(self.warmup):
                self._spawn(commit, root, module)
            self.seconds["warmup"] += time.perf_counter() - t0
            self._warm.add(commit)
        t0 = time.perf_counter()
        sample = self._spawn(commit, root, module)
        self.seconds["samples"] += time.perf_counter() - t0
        return sample

    def _spawn(self, commit: str, root: Path, module: str | None) -> Sample:
        env = dict(os.environ)
        env.pop("PYTHONHOME", None)
        env["PYTHONPATH"] = str(root)
        env["PYTHONHASHSEED"] = "0"
        env["PYTHONWARNINGS"] = "ignore"
        env["PYTHONIOENCODING"] = "utf-8"
        if self.pin_threads:
            env.update({v: "1" for v in THREAD_VARS})
        cmd = [self.python, str(HARNESS), "--workload", str(self.workload_path), "--repeat", str(self.inner_repeat)]
        if module:
            cmd += ["--expect-module", module, "--expect-root", str(root)]
        start = time.perf_counter()
        returncode, stdout, stderr = self._run_guarded(cmd, env, commit)
        wall = time.perf_counter() - start
        self.runs += 1
        line = next((l for l in stdout.splitlines() if l.startswith(MARK)), None)
        if returncode != 0 or line is None:
            raise BenchmarkError(f"{commit[:10]}: benchmark failed (exit {returncode}):\n{stderr.strip()[-1500:]}")
        data = json.loads(line[len(MARK):])
        number = data["number"] or 1
        per_call = [t / number for t in data["times"]]
        return Sample(commit, STATS[self.stat](per_call), per_call, wall, data.get("python", ""))

    def _run_guarded(self, cmd, env: dict, commit: str, *, shell: bool = False, cwd: Path | None = None,
                     timeout: float | None = None, limit_memory: bool = True) -> tuple[int, str, str]:
        """Run one sample with a TIME and a MEMORY limit (process tree killed when exceeded).

        Why memory: some symbolic workloads (sympy-26057 charpoly of a 10x10 symbol matrix,
        sympy-26063 gauss_jordan_solve) blow up exponentially at some commits; on a laptop the
        machine starts swapping and freezes (VS Code included) long before a timeout fires.
        Output goes to files, not pipes, so a chatty workload can never deadlock us.
        """
        out_path = Path(self._tmp.name) / "stdout.txt"
        err_path = Path(self._tmp.name) / "stderr.txt"
        with open(out_path, "wb") as fo, open(err_path, "wb") as fe:
            proc = subprocess.Popen(cmd, cwd=str(cwd or self._tmp.name), env=env, stdout=fo, stderr=fe, shell=shell)
            limit = timeout or self.timeout
            start = time.monotonic()
            killed = None
            while proc.poll() is None:
                time.sleep(0.05 if time.monotonic() - start < 2 else 0.25)
                if time.monotonic() - start > limit:
                    killed = f"timed out after {limit:.0f} s"
                elif limit_memory and self.max_memory_mb and _tree_rss_mb(proc.pid) > self.max_memory_mb:
                    killed = f"used more than {self.max_memory_mb} MB of memory (workload blows up at this commit)"
                if killed:
                    _kill_tree(proc)
                    raise BenchmarkError(f"{commit[:10]}: benchmark {killed}")
        read = lambda p: p.read_text(encoding="utf-8", errors="replace")
        return proc.returncode, read(out_path), read(err_path)

    # -- command benchmarks (perfhound.yaml) ---------------------------------------------------
    def _command_env(self, tree: Path) -> dict:
        env = dict(os.environ)
        env.pop("PYTHONHOME", None)
        env["PYTHONPATH"] = str(tree / "src") if (tree / "src").is_dir() else str(tree)
        env["PYTHONHASHSEED"] = "0"
        env["PYTHONIOENCODING"] = "utf-8"
        # `python` inside the command = the benchmark interpreter (its folder first on PATH)
        env["PATH"] = str(Path(self.python).parent) + os.pathsep + env.get("PATH", "")
        if self.pin_threads:
            env.update({v: "1" for v in THREAD_VARS})
        return env

    def _run_command_sample(self, commit: str, tree: Path) -> Sample:
        b = self.case.benchmark
        env = self._command_env(tree)
        if b.setup and commit not in self._setup_done:
            t0 = time.perf_counter()
            # no memory limit for setup: a parallel C/C++ build (pandas: many compilers at once) legitimately needs
            # more than the benchmark limit; the limit is there to stop a runaway WORKLOAD, not a build
            code, out, err = self._run_guarded(b.setup, env, commit, shell=True, cwd=tree, timeout=max(self.timeout, 3600),
                                               limit_memory=False)
            if code != 0:
                raise BenchmarkError(f"{commit[:10]}: setup failed (exit {code}): {b.setup}\n{(err or out).strip()[-1500:]}")
            self.seconds["warmup"] += time.perf_counter() - t0
            self._setup_done.add(commit)
        if commit not in self._warm:
            t0 = time.perf_counter()
            for _ in range(self.warmup):
                self._one_command(commit, tree, env)
            self.seconds["warmup"] += time.perf_counter() - t0
            self._warm.add(commit)
        t0 = time.perf_counter()
        sample = self._one_command(commit, tree, env)
        self.seconds["samples"] += time.perf_counter() - t0
        return sample

    def _one_command(self, commit: str, tree: Path, env: dict) -> Sample:
        """One run of the benchmark command. Its wall time is measured INSIDE a tiny Python wrapper that
        blocks on the command (_TIMER): the guard loop in _run_guarded only polls every 50-250 ms, so the
        outer clock would round every run up to the next poll - found 2026-11-30, a 31 ms and a 40 ms
        command both measured 52 ms and the slowdown vanished. Script workloads time themselves (harness).
        """
        b = self.case.benchmark
        start = time.perf_counter()
        code, out, err = self._run_guarded([sys.executable, "-c", _TIMER, b.command], env, commit, cwd=tree)
        wall = time.perf_counter() - start
        lines = out.rstrip("\n").split("\n") if out else []
        if lines and lines[-1].startswith(_WALL_MARK):
            wall = float(lines[-1][len(_WALL_MARK):])
            out = "\n".join(lines[:-1]) + ("\n" if len(lines) > 1 else "")
        self.runs += 1
        if code != 0:
            raise BenchmarkError(f"{commit[:10]}: benchmark command failed (exit {code}): {b.command}\n{(err or out).strip()[-1500:]}")
        value = read_metric(b.metric, out, wall)
        if not value > 0:
            raise BenchmarkError(f"{commit[:10]}: metric must be a positive number, got {value}")
        return Sample(commit, value, [value], wall, "")

    def trace_files(self, commit: str) -> set[str] | None:
        """Repository files (relative, '/'-separated) whose Python code runs when the workload runs at `commit`.

        One extra process under a profiler (script workloads only; None for command benchmarks or on failure).
        Used to tell commits that change code the benchmark executes from commits that cannot affect it.
        """
        if self.framework != "script":
            return None
        tree = self._tree(commit)
        root, module = self._import_root(tree)
        out = Path(self._tmp.name) / "trace.json"
        env = dict(os.environ)
        env.pop("PYTHONHOME", None)
        env.update({"PYTHONPATH": str(root), "PYTHONHASHSEED": "0", "PYTHONWARNINGS": "ignore",
                    "PYTHONIOENCODING": "utf-8"})
        # repeat 2: many workloads print statistics.stdev(runtimes), which needs two values
        cmd = [self.python, str(HARNESS), "--workload", str(self.workload_path), "--repeat", "2",
               "--trace-out", str(out)]
        out.unlink(missing_ok=True)
        try:
            self._run_guarded(cmd, env, commit)      # exit code ignored: the trace is written before any failure
            if not out.exists():
                return None
            files = json.loads(out.read_text(encoding="utf-8"))
        except (BenchmarkError, ValueError, OSError):
            return None
        base = os.path.normcase(os.path.realpath(tree))
        rel = set()
        for f in files:
            full = os.path.normcase(os.path.realpath(f))
            if full.startswith(base + os.sep):
                rel.add(os.path.relpath(full, base).replace(os.sep, "/"))
        return rel

    def measure(self, commit: str, n: int) -> list[Sample]:
        return [self.run_once(commit) for _ in range(n)]

    def measure_interleaved(self, a: str, b: str, rounds: int) -> dict[str, list[Sample]]:
        """ABBA ABBA ...: 2 samples of each commit per round."""
        out: dict[str, list[Sample]] = {a: [], b: []}
        for r in range(rounds):
            for c in (a, b, b, a):
                s = self.run_once(c)
                out[c].append(s)
                self.log(f"    round {r + 1}/{rounds} {c[:10]} {s.value * 1000:9.2f} ms   (process {s.wall:.1f} s)")
        return out

    def close(self) -> None:
        for wt in self._trees.values():
            wt.close()
        self._trees.clear()
        self._tmp.cleanup()

    def __enter__(self) -> "BenchmarkRunner":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
