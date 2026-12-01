"""Turn asv-runner cases (framework "asv", e.g. pandas) into COMMAND cases that measure_windows.py can record.

    python scripts/asv_to_command.py data/cases_asv_pandas_n20_seed0.jsonl --out data/cases_pandas_cmd.jsonl \
        --ids pandas-asv-73 pandas-asv-23

Per case:
  * benchmark code: asv_bench/ of the case's BAD commit, extracted ONCE to data/asv_bench/<bad[:10]>/, so every
    tested commit runs the same benchmark (scripts/asv_bench.py loads it from there);
  * setup (once per tested commit): the commit is copied into ONE fixed source folder with rsync --checksum
    (files that did not change keep their old time stamps) and built there with meson into ONE fixed build
    folder, then installed into <worktree>/.ph_build. meson rebuilds only what changed since the previous
    commit; most pandas commits change only .py files, so most builds take seconds, not minutes;
  * command: PYTHONPATH=<worktree>/.ph_build python scripts/asv_bench.py ... -> prints `took <s>`.
Linux / WSL only (rsync, a C compiler, ccache optional). Paths are absolute: run it where you will record.
Each case gets its own environment with the packages of its bad commit's date (see case_env).
The culprit stays in the case for SCORING only (measure_windows hides it from every strategy).
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from perfhound.gateway.fetcher import RepoFetcher  # noqa: E402

DEFAULT_IDS = ["pandas-asv-73", "pandas-asv-23", "pandas-asv-108", "pandas-asv-65", "pandas-asv-86", "pandas-asv-70",
               "pandas-asv-46", "pandas-asv-84", "pandas-asv-141", "pandas-asv-55", "pandas-asv-139"]


def _uv() -> str:
    try:
        from uv import find_uv_bin  # type: ignore
        return find_uv_bin()
    except Exception:
        exe = shutil.which("uv")
        if exe:
            return exe
    raise SystemExit("uv not found: pip install uv (or put it on PATH)")


def extract_tree(repo: Path, rev: str, path: str, dest: Path) -> None:
    """Copy `path` at `rev` into dest, file by file. (git archive returns an EMPTY archive in the gateway's
    partial clones - file contents are fetched on demand - while `git cat-file` fetches them.)"""
    listing = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "-z", rev, path + "/"],
                             capture_output=True, check=True).stdout.decode("utf-8")
    n = 0
    for entry in filter(None, listing.split("\0")):
        meta, name = entry.split("\t", 1)
        mode, kind, sha = meta.split()
        if kind != "blob":
            continue
        data = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", sha], capture_output=True, check=True).stdout
        target = dest / Path(name).relative_to(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        n += 1
    if not n:
        raise SystemExit(f"no files under {path} at {rev[:10]}")


BUILD_TOOLS = ["meson-python", "meson", "ninja", "cython", "numpy", "versioneer", "python-dateutil", "tzdata"]
# pandas' asv.conf.json "matrix": the CI benchmarked with these installed (some change pandas' speed, e.g. numexpr)
ASV_EXTRAS = ["matplotlib", "sqlalchemy", "scipy", "numba", "numexpr", "pyarrow", "openpyxl", "xlsxwriter", "xlrd",
              "odfpy", "jinja2"]


def case_env(uv: str, envs: Path, key: str, as_of: str, python_version: str) -> Path:
    """A venv per case with every package AS IT EXISTED at the bad commit (uv --exclude-newer).

    Why: built with today's numpy 2.5 / Cython 3.3, pandas commits from 2025 compile but SEGFAULT in date_range
    (seen 1 Dec: pandas-asv-55, -86, -108); with numpy 2.3.5 / Cython 3.2.3 (as of 2025-12-22) -86 runs fine.
    The asv-runner CI also measured each commit with the packages of its own time.
    """
    d = envs / key
    py = d / "bin" / "python"
    if (d / "perfhound-env-ok").exists():
        return py
    shutil.rmtree(d, ignore_errors=True)
    subprocess.run([uv, "venv", "-q", "-p", python_version, str(d)], check=True)
    base = [uv, "pip", "install", "-q", "--python", str(py), "--exclude-newer", as_of]
    if subprocess.run([*base, *BUILD_TOOLS, *ASV_EXTRAS]).returncode != 0:
        print(f"  [{key}] the asv extras do not resolve as of {as_of}: build tools only", flush=True)
        subprocess.run([*base, *BUILD_TOOLS], check=True)
    (d / "perfhound-env-ok").write_text(as_of + "\n", encoding="utf-8")
    return py


def setup_command(uv: str, python: str, src: Path, build: Path) -> str:
    q = shlex.quote
    jobs = max(2, (os.cpu_count() or 4) // 2)       # half the cores: a full pandas build at -j12 can fill WSL's RAM
    # Incremental builds are only safe while the C/Cython INTERFACES stay the same: ninja does not always rebuild a
    # .pyx whose cimported .pxd changed, and a stale extension then segfaults (seen 1 Dec: pandas-asv-86 / -108 after
    # building a commit months apart). So: fingerprint every .pxd/.pxi/.h/.hpp/meson.build; if it differs from the
    # last build's, the build folder is wiped and the commit is built from scratch (ccache still helps).
    hdr = f'{q(str(build))}.interfaces'
    return (f'T="$PWD" && rm -rf "$T/.ph_build" && mkdir -p {q(str(src))} && '
            f'rsync -r --checksum --delete --exclude .ph_build ./ {q(str(src))}/ && cd {q(str(src))} && '
            f'H=$(find . -path ./.git -prune -o -type f \\( -name "*.pxd" -o -name "*.pxi" -o -name "*.h" -o -name "*.hpp" '
            f'-o -name meson.build -o -name meson.options \\) -print0 | sort -z | xargs -0 sha1sum | sha1sum | cut -c1-40) && '
            f'if [ "$(cat {hdr} 2>/dev/null)" != "$H" ]; then rm -rf {q(str(build))}; echo "interfaces changed: full build"; fi && '
            f'CC="${{CC:-ccache gcc}}" CXX="${{CXX:-ccache g++}}" {q(uv)} pip install -q --python {q(python)} '
            f'--no-build-isolation --no-deps -C build-dir={q(str(build))} -C compile-args=-j{jobs} --target "$T/.ph_build" . && '
            f'echo "$H" > {hdr}')


def bench_command(python: str, bench_dir: Path, name: str, params: str) -> str:
    q = shlex.quote
    return (f'PYTHONPATH="$PWD/.ph_build" {q(python)} {q(str(HERE / "asv_bench.py"))} --bench-dir {q(str(bench_dir))} '
            f'--name {q(name)} --params {q(params)}')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", nargs="*", default=DEFAULT_IDS, help="case id prefixes (default: 11 small regressions)")
    ap.add_argument("--work", default=str(Path.home() / ".perfhound" / "asv-build"),
                    help="source folder shared by all commits; a build folder and an environment per case")
    ap.add_argument("--python", default="3.12", help="Python version of the per-case environments")
    args = ap.parse_args()
    if shutil.which("rsync") is None:
        raise SystemExit("rsync not found: sudo apt install -y rsync")
    uv = _uv()
    work = Path(args.work).resolve()
    fetcher = RepoFetcher()
    out_lines, done = [], []
    for line in Path(args.cases).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        short = c["case_id"].split(":")[-1]
        if not any(short.startswith(i + "__") or short == i for i in args.ids):
            continue
        b = c["benchmark"]
        if b.get("framework") != "asv":
            continue
        repo = fetcher.fetch(c["repo"])
        bench_dir = (ROOT / "data" / "asv_bench" / c["bad"][:10]).resolve()
        if not (bench_dir / "benchmarks" / "__init__.py").is_file():
            extract_tree(repo, c["bad"], "asv_bench/benchmarks", bench_dir / "benchmarks")
        project = c.get("metadata", {}).get("upstream_repo", c["repo"]).rstrip("/").split("/")[-1]
        when = subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%cs", c["bad"]],
                              capture_output=True, text=True, check=True).stdout.strip()
        as_of = f"{when}T23:59:59Z"
        key = c["bad"][:10]
        print(f"  env for {short} (packages as of {when})", flush=True)
        python = str(case_env(uv, work / "envs", key, as_of, args.python))
        c.setdefault("metadata", {})["env"] = {"python": args.python, "as_of": as_of, "extras": ASV_EXTRAS}
        c["benchmark"] = {
            "name": b["name"], "framework": "command", "workload": None, "params": {"asv_params": b["params"].get("asv_params", "")},
            "unit": "seconds", "higher_is_better": False,
            "setup": setup_command(uv, python, work / f"{project}-src", work / f"{project}-build-{key}"),
            "command": bench_command(python, bench_dir, b["name"], b["params"].get("asv_params", "")),
            "metric": {"type": "regex", "pattern": r"took ([0-9.eE+-]+)"},
        }
        out_lines.append(json.dumps(c))
        done.append(f"{short}  {b['name']}({b['params'].get('asv_params', '')})  expected {c.get('expected_magnitude', 0) * 100:.0f} %")
    Path(args.out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"{len(out_lines)} command cases -> {args.out}")
    for d in done:
        print("  " + d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
