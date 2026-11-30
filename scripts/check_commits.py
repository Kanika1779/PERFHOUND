"""Measure chosen commits of a perfhound.yaml case side by side - to CHECK a culprit by hand.

    python scripts/check_commits.py examples/networkx_regression.yaml 0ed564b~1 0ed564b eec4012~1 eec4012 --rounds 10

Commits are measured round-robin (A B C D, D C B A, ...) so slow drift on the laptop hits all of them equally.
Prints the median time per commit and its ratio to the FIRST commit given. The culprit is the commit
where the ratio jumps, and the jump must be clearly bigger than the spread (min-max) of the commits around it.
Independent of the localizer: no prior, no SPRT, just measurements.
"""

from __future__ import annotations

import argparse
import statistics
import sys

from perfhound.bench import BenchmarkRunner, EnvManager, infer_env
from perfhound.gateway.fetcher import RepoFetcher
from perfhound.gateway.gitcmd import run_git
from perfhound.gateway.sources.yaml_spec import load_spec
from perfhound.localize import commit_date


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("commits", nargs="+", help="shas, tags or sha~1 (parent)")
    ap.add_argument("--rounds", type=int, default=10, help="processes per commit (default 10)")
    ap.add_argument("--repeat", type=int, default=5, help="repetitions inside one process (default 5)")
    ap.add_argument("--case", help="case name, if the spec has several")
    args = ap.parse_args()
    cases = load_spec(args.spec)
    case = next((c for c in cases if not args.case or c.case_id.endswith(":" + args.case)), None)
    if case is None:
        raise SystemExit("no such case")
    repo = RepoFetcher().fetch(case.repo)
    shas = [run_git(repo, "rev-parse", "--verify", c + "^{commit}").stdout.strip() for c in args.commits]
    python = EnvManager().python_for(infer_env(case, commit_date(repo, case.bad)))
    values: dict[str, list[float]] = {s: [] for s in shas}
    with BenchmarkRunner(case, repo, python, inner_repeat=args.repeat, warmup=1) as r:
        for i in range(args.rounds):
            order = shas if i % 2 == 0 else shas[::-1]
            for s in order:
                values[s].append(r.run_once(s).value)
            print(f"  round {i + 1}/{args.rounds} done", file=sys.stderr)
    base = statistics.median(values[shas[0]])
    print(f"\n{'commit':<12} {'median ms':>10} {'min..max ms':>17} {'ratio':>7}  subject")
    for name, s in zip(args.commits, shas):
        v = values[s]
        subject = run_git(repo, "show", "-s", "--format=%s", s).stdout.strip()[:60]
        print(f"{name:<12} {statistics.median(v) * 1000:10.3f} {min(v) * 1000:8.3f}..{max(v) * 1000:<8.3f}"
              f" {statistics.median(v) / base:7.3f}  {subject}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
