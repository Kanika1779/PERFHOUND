"""Runs ONE benchmark sample inside the benchmark environment (a separate Python).

Standalone on purpose: it runs under the case's own interpreter (possibly Python 3.7),
so it must not import perfhound and must stay Python 3.7 compatible.

    python harness.py --workload W.py --repeat 5 --expect-module dask --expect-root <worktree>

Executes the workload script with timeit.repeat patched so the raw timings are
captured (and the repeat count is ours), then checks that the code under test
was imported from the worktree - not from site-packages. Prints one line:
    @@PERFHOUND@@{"times": [...], "number": 1, "module_file": "..."}
"""

import argparse
import io
import json
import os
import sys
import timeit

MARK = "@@PERFHOUND@@"


def _trace(original, a, kw):
    """Run the timed statement once (repeat=1, number=1) and return every source file a Python function
    was called from while it ran. Not timed: the profiler hook makes calls slow."""
    a = list(a)
    kw = dict(kw)
    if len(a) >= 4:
        a[3] = 1
    else:
        kw["repeat"] = 1
    if len(a) >= 5:
        a[4] = 1
    else:
        kw["number"] = 1
    files = set()

    def hook(frame, event, arg):
        if event == "call":
            files.add(frame.f_code.co_filename)

    stmt = a[0] if a else kw.get("stmt")
    if callable(stmt):
        # only the TIMED statement: code that runs in setup() cannot change the measured time

        def traced_stmt():
            sys.setprofile(hook)
            try:
                return stmt()
            finally:
                sys.setprofile(None)

        if a:
            a[0] = traced_stmt
        else:
            kw["stmt"] = traced_stmt
        original(*a, **kw)
        return files
    sys.setprofile(hook)                 # statement given as a string: setup is traced too (a superset)
    try:
        original(*a, **kw)
    finally:
        sys.setprofile(None)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workload", required=True)
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--expect-module", default=None)
    ap.add_argument("--expect-root", default=None)
    ap.add_argument("--trace-out", default=None,
                    help="also run the workload ONCE more under a profiler and write the source files it executed")
    args = ap.parse_args()

    captured = []
    traced = set()
    original = timeit.repeat

    def patched(*a, **kw):
        a = list(a)
        if len(a) >= 4:
            a[3] = args.repeat
        else:
            kw["repeat"] = args.repeat
        number = kw.get("number", a[4] if len(a) >= 5 else 1000000)
        if args.trace_out and not traced:
            # trace FIRST, on cold caches: after the timed runs, memoized code (sympy @cacheit) no longer runs
            traced.update(_trace(original, a, kw))
            with open(args.trace_out, "w", encoding="utf-8") as fh:     # now: later workload code may fail
                json.dump(sorted(traced), fh)
        times = original(*a, **kw)
        captured.append({"number": number, "times": list(times)})
        return times

    timeit.repeat = patched
    with open(args.workload, "r", encoding="utf-8") as fh:
        source = fh.read()
    glb = {"__name__": "__main__", "__file__": args.workload}
    real_stdout = sys.stdout
    sys.stdout = io.StringIO()          # the workload's own prints are not our output
    try:
        exec(compile(source, args.workload, "exec"), glb)
    finally:
        sys.stdout = real_stdout

    if not captured:
        sys.stderr.write("workload never called timeit.repeat - unsupported workload format\n")
        return 3
    module_file = None
    if args.expect_module:
        mod = sys.modules.get(args.expect_module)
        module_file = getattr(mod, "__file__", None) if mod else None
        if not module_file:
            sys.stderr.write("module %r was not imported by the workload\n" % args.expect_module)
            return 4
        root = os.path.normcase(os.path.realpath(args.expect_root))
        got = os.path.normcase(os.path.realpath(module_file))
        if not got.startswith(root + os.sep):
            sys.stderr.write("WRONG CODE UNDER TEST: %s imported from %s, expected under %s\n"
                             % (args.expect_module, module_file, args.expect_root))
            return 5
    last = captured[-1]
    print(MARK + json.dumps({"times": last["times"], "number": last["number"], "module_file": module_file,
                             "python": sys.version.split()[0]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
